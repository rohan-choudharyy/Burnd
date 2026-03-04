"""Offline-safe fallback provider."""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

from burner.models import EmailPublic, EmailSecret, InboxMessage, ProviderStatus
from burner.providers.email.base import EmailProvider


class StubEmailProvider(EmailProvider):
    @property
    def name(self) -> str:
        return "stub"

    def create_account(self, username_hint: str) -> tuple[EmailPublic, EmailSecret]:
        address = f"{username_hint}-{secrets.token_hex(2)}@temp.example.com"
        token = secrets.token_urlsafe(24)
        password = secrets.token_urlsafe(12)
        public = EmailPublic(
            provider=self.name,
            address=address,
            poll_url="stub://messages",
            note="offline fallback provider",
        )
        secret = EmailSecret(provider=self.name, address=address, password=password, token=token)
        return public, secret

    def poll_messages(self, secret: EmailSecret, limit: int = 20) -> list[InboxMessage]:
        _ = limit
        return [
            InboxMessage(
                id="stub-msg-1",
                from_address="noreply@example.com",
                subject="Stub inbox has no live provider connection",
                preview=f"Address: {secret.address}",
                received_at=datetime.now(timezone.utc),
            )
        ]

    def delete_account(self, secret: EmailSecret) -> bool:
        _ = secret
        return True

    def status(self) -> ProviderStatus:
        return ProviderStatus(name=self.name, healthy=True, last_error=None)

