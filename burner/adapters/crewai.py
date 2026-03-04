"""CrewAI tool adapters."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from burner.models import IdentityRequest
from burner.sdk.client import BurnerClient


@dataclass
class CrewAIToolWrapper:
    name: str
    description: str
    run: Callable[..., object]

    def __call__(self, *args, **kwargs) -> object:  # type: ignore[no-untyped-def]
        return self.run(*args, **kwargs)


def get_crewai_tools(client: BurnerClient | None = None) -> list[CrewAIToolWrapper]:
    """Return CrewAI-compatible callable tool wrappers."""
    sdk = client or BurnerClient()

    def create_identity(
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
            include_email=include_email,
            include_browser_profile=include_browser_profile,
            tags=tags or [],
            purpose=purpose,
            provider=provider,
            target_domain=target_domain,
            ttl_seconds=ttl_seconds,
        )
        bundle = sdk.create_identity(request, include_secrets=include_secrets)
        return bundle.model_dump(mode="json")

    def poll_inbox(identity_id: str, limit: int = 20) -> list[dict[str, object]]:
        return [m.model_dump(mode="json") for m in sdk.poll_inbox(identity_id, limit=limit)]

    def rotate_identity(
        identity_id: str,
        reason: str | None = None,
        include_secrets: bool = False,
    ) -> dict[str, object]:
        bundle = sdk.rotate_identity(identity_id, reason=reason, include_secrets=include_secrets)
        return bundle.model_dump(mode="json")

    def dispose_identity(identity_id: str) -> str:
        sdk.dispose_identity(identity_id)
        return "disposed"

    return [
        CrewAIToolWrapper(
            name="create_identity",
            description="Create a burner identity for automated workflows.",
            run=create_identity,
        ),
        CrewAIToolWrapper(
            name="poll_inbox",
            description="Poll inbox for verification emails.",
            run=poll_inbox,
        ),
        CrewAIToolWrapper(
            name="rotate_identity",
            description="Rotate an existing identity.",
            run=rotate_identity,
        ),
        CrewAIToolWrapper(
            name="dispose_identity",
            description="Dispose an identity and clean up records.",
            run=dispose_identity,
        ),
    ]

