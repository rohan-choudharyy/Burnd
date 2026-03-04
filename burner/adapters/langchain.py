"""LangChain tool adapters."""

from __future__ import annotations

from pydantic import BaseModel, Field

from burner.models import IdentityRequest
from burner.sdk.client import BurnerClient


class CreateIdentityInput(BaseModel):
    task: str = Field(min_length=1)
    region: str = "US"
    purpose: str | None = None
    provider: str = "mailtm"
    target_domain: str | None = None
    tags: list[str] = Field(default_factory=list)
    ttl_seconds: int = 3600
    include_browser_profile: bool = True
    include_email: bool = True
    include_secrets: bool = False


class PollInboxInput(BaseModel):
    identity_id: str
    limit: int = Field(default=20, ge=1, le=200)


class RotateIdentityInput(BaseModel):
    identity_id: str
    reason: str | None = None
    include_secrets: bool = False


class DisposeIdentityInput(BaseModel):
    identity_id: str


def get_langchain_tools(client: BurnerClient | None = None) -> list[object]:
    """Return LangChain StructuredTool set."""
    try:
        from langchain_core.tools import StructuredTool  # type: ignore[import-not-found]
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise ImportError(
            "LangChain adapter requires langchain-core. Install with: pip install burner[langchain]"
        ) from exc

    sdk = client or BurnerClient()

    def _create_identity(
        task: str,
        region: str = "US",
        purpose: str | None = None,
        provider: str = "mailtm",
        target_domain: str | None = None,
        tags: list[str] | None = None,
        ttl_seconds: int = 3600,
        include_browser_profile: bool = True,
        include_email: bool = True,
        include_secrets: bool = False,
    ) -> dict[str, object]:
        request = IdentityRequest(
            task=task,
            region=region,
            purpose=purpose,
            provider=provider,
            target_domain=target_domain,
            tags=tags or [],
            ttl_seconds=ttl_seconds,
            include_browser_profile=include_browser_profile,
            include_email=include_email,
        )
        bundle = sdk.create_identity(request, include_secrets=include_secrets)
        return bundle.model_dump(mode="json")

    def _poll(identity_id: str, limit: int = 20) -> list[dict[str, object]]:
        return [m.model_dump(mode="json") for m in sdk.poll_inbox(identity_id, limit=limit)]

    def _rotate(
        identity_id: str,
        reason: str | None = None,
        include_secrets: bool = False,
    ) -> dict[str, object]:
        bundle = sdk.rotate_identity(identity_id, reason=reason, include_secrets=include_secrets)
        return bundle.model_dump(mode="json")

    def _dispose(identity_id: str) -> str:
        sdk.dispose_identity(identity_id)
        return "disposed"

    return [
        StructuredTool.from_function(
            name="create_identity",
            description="Create a burner identity with optional email and browser profile.",
            func=_create_identity,
            args_schema=CreateIdentityInput,
        ),
        StructuredTool.from_function(
            name="poll_inbox",
            description="Poll messages for a burner identity inbox.",
            func=_poll,
            args_schema=PollInboxInput,
        ),
        StructuredTool.from_function(
            name="rotate_identity",
            description="Rotate an existing burner identity and dispose the old one.",
            func=_rotate,
            args_schema=RotateIdentityInput,
        ),
        StructuredTool.from_function(
            name="dispose_identity",
            description="Dispose an identity and revoke local records.",
            func=_dispose,
            args_schema=DisposeIdentityInput,
        ),
    ]
