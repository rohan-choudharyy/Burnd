"""Core identity lifecycle manager used by SDK and service layers."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import UUID

from burner.browser_manager import default_browser_profile
from burner.config import BurnerSettings, get_settings
from burner.errors import PolicyError, ProviderError, ValidationError
from burner.logging import get_logger
from burner.models import (
    EmailPublic,
    EmailSecret,
    IdentityBundle,
    IdentityPublic,
    IdentityRequest,
    IdentitySecrets,
    InboxMessage,
)
from burner.persona import generate_persona_profile
from burner.providers.email import EmailProviderRegistry, MailTmProvider, StubEmailProvider
from burner.security import GuardrailPolicy, evaluate_request
from burner.security.redaction import redact_value
from burner.storage import EncryptedFileStorage, IdentityStorage, InMemoryStorage


def _build_default_registry() -> EmailProviderRegistry:
    registry = EmailProviderRegistry()
    registry.register(MailTmProvider())
    registry.register(StubEmailProvider())
    return registry


def _build_storage(settings: BurnerSettings) -> IdentityStorage:
    if settings.encrypted_storage_key:
        return EncryptedFileStorage(settings.encrypted_storage_path, settings.encrypted_storage_key)
    return InMemoryStorage()


class IdentityManager:
    def __init__(
        self,
        *,
        settings: BurnerSettings | None = None,
        storage: IdentityStorage | None = None,
        provider_registry: EmailProviderRegistry | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.storage = storage or _build_storage(self.settings)
        self.provider_registry = provider_registry or _build_default_registry()
        self.guardrail_policy = GuardrailPolicy(
            mode=self.settings.guardrail_mode,
            allowed_target_domains=tuple(self.settings.allowed_target_domains),
            allowed_purposes=tuple(self.settings.allowed_purposes),
            max_identity_ttl_seconds=self.settings.max_identity_ttl_seconds,
            max_rotations_per_hour=self.settings.max_rotations_per_hour,
        )
        self.logger = get_logger(component="identity_manager")

    @staticmethod
    def _utc_now() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    def _parse_identity_id(identity_id: str | UUID) -> UUID:
        return identity_id if isinstance(identity_id, UUID) else UUID(identity_id)

    def create_identity(self, request: IdentityRequest, *, include_secrets: bool = False) -> IdentityBundle:
        decision = evaluate_request(request, self.guardrail_policy)
        if not decision.allowed:
            raise PolicyError(f"identity request blocked by guardrails: {decision.violations}")
        if decision.violations:
            self.logger.warning(
                "guardrail_violations",
                decision=redact_value(decision.model_dump(mode="json")),
                task=request.task,
            )

        persona = generate_persona_profile(task=request.task, region=request.region)
        email_public: EmailPublic | None = None
        email_secret: EmailSecret | None = None

        if request.include_email:
            providers = self.provider_registry.resolve_order(
                request.provider, self.settings.provider_fallback_order
            )
            last_error: Exception | None = None
            for provider in providers:
                try:
                    email_public, email_secret = provider.create_account(persona.username)
                    break
                except Exception as exc:
                    self.logger.warning(
                        "provider_failed",
                        provider=provider.name,
                        error=str(exc),
                        username=persona.username,
                    )
                    last_error = exc
                    continue
            if email_public is None or email_secret is None:
                if isinstance(last_error, Exception):
                    raise ProviderError(f"all providers failed: {last_error}") from last_error
                raise ProviderError("all providers failed with unknown error")

        browser_profile = default_browser_profile(request.region) if request.include_browser_profile else None

        now = self._utc_now()
        public = IdentityPublic(
            task=request.task,
            region=request.region,
            provider=email_public.provider if email_public else request.provider,
            tags=request.tags,
            purpose=request.purpose,
            target_domain=request.target_domain,
            persona=persona,
            email=email_public,
            browser_profile=browser_profile,
            created_at=now,
            expires_at=now + timedelta(seconds=request.ttl_seconds),
        )

        secrets = (
            IdentitySecrets(identity_id=public.identity_id, email=email_secret)
            if email_secret is not None
            else None
        )
        self.storage.save(public, secrets)

        bundle = IdentityBundle(public=public, secrets=secrets if include_secrets else None)
        self.logger.info(
            "identity_created",
            identity_id=str(public.identity_id),
            include_secrets=include_secrets,
            provider=public.provider,
        )
        return bundle

    def get_identity(self, identity_id: str | UUID, *, include_secrets: bool = False) -> IdentityBundle:
        parsed = self._parse_identity_id(identity_id)
        public = self.storage.get_public(parsed)
        secrets = self.storage.get_secrets(parsed) if include_secrets else None
        return IdentityBundle(public=public, secrets=secrets)

    def poll_inbox(self, identity_id: str | UUID, limit: int = 20) -> list[InboxMessage]:
        parsed = self._parse_identity_id(identity_id)
        public = self.storage.get_public(parsed)
        secrets = self.storage.get_secrets(parsed)
        if public.email is None:
            raise ValidationError("identity has no email account")
        if secrets is None or secrets.email is None:
            raise ValidationError("email secrets are not available; cannot poll inbox")
        provider = self.provider_registry.get(public.email.provider)
        return provider.poll_messages(secrets.email, limit=limit)

    def rotate_identity(
        self,
        identity_id: str | UUID,
        reason: str | None = None,
        *,
        include_secrets: bool = False,
    ) -> IdentityBundle:
        parsed = self._parse_identity_id(identity_id)
        now = self._utc_now()
        count = self.storage.rotations_last_hour(parsed, now)
        if count >= self.guardrail_policy.max_rotations_per_hour:
            message = f"rotation limit exceeded ({count}/{self.guardrail_policy.max_rotations_per_hour})"
            if self.guardrail_policy.mode == "enforce":
                raise PolicyError(message)
            self.logger.warning("rotation_policy_warning", identity_id=str(parsed), message=message)
        self.storage.record_rotation(parsed, now)

        current = self.storage.get_public(parsed)
        request = IdentityRequest(
            task=current.task,
            region=current.region,
            include_email=current.email is not None,
            include_browser_profile=current.browser_profile is not None,
            tags=current.tags,
            purpose=current.purpose,
            target_domain=current.target_domain,
            provider=current.provider,
            ttl_seconds=self.settings.default_ttl_seconds,
        )
        if reason:
            self.logger.info("identity_rotate_requested", identity_id=str(parsed), reason=reason)

        new_bundle = self.create_identity(request, include_secrets=include_secrets)
        self.dispose_identity(parsed)
        return new_bundle

    def dispose_identity(self, identity_id: str | UUID) -> None:
        parsed = self._parse_identity_id(identity_id)
        public = self.storage.get_public(parsed)
        secrets = self.storage.get_secrets(parsed)

        if public.email and secrets and secrets.email:
            try:
                provider = self.provider_registry.get(public.email.provider)
                provider.delete_account(secrets.email)
            except Exception as exc:
                self.logger.warning("provider_dispose_failed", identity_id=str(parsed), error=str(exc))

        self.storage.delete(parsed)
        self.logger.info("identity_disposed", identity_id=str(parsed))

    def cleanup_expired(self) -> int:
        now = self._utc_now()
        expired = self.storage.list_expired(now)
        for identity_id in expired:
            self.dispose_identity(identity_id)
        return len(expired)

    async def acreate_identity(self, request: IdentityRequest, *, include_secrets: bool = False) -> IdentityBundle:
        return await asyncio.to_thread(self.create_identity, request, include_secrets=include_secrets)

    async def aget_identity(self, identity_id: str | UUID, *, include_secrets: bool = False) -> IdentityBundle:
        return await asyncio.to_thread(self.get_identity, identity_id, include_secrets=include_secrets)

    async def apoll_inbox(self, identity_id: str | UUID, limit: int = 20) -> list[InboxMessage]:
        return await asyncio.to_thread(self.poll_inbox, identity_id, limit)

    async def arotate_identity(
        self, identity_id: str | UUID, reason: str | None = None, *, include_secrets: bool = False
    ) -> IdentityBundle:
        return await asyncio.to_thread(
            self.rotate_identity,
            identity_id,
            reason,
            include_secrets=include_secrets,
        )

    async def adispose_identity(self, identity_id: str | UUID) -> None:
        await asyncio.to_thread(self.dispose_identity, identity_id)

    async def acleanup_expired(self) -> int:
        return await asyncio.to_thread(self.cleanup_expired)

