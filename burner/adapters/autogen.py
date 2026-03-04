"""AutoGen function adapter helpers."""

from __future__ import annotations

from typing import Any, Callable

from burner.models import IdentityRequest
from burner.sdk.client import BurnerClient


def get_autogen_function_map(client: BurnerClient | None = None) -> dict[str, Callable[..., Any]]:
    """Return function map consumable by AutoGen-style registration APIs."""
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
        return [msg.model_dump(mode="json") for msg in sdk.poll_inbox(identity_id, limit=limit)]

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

    return {
        "create_identity": create_identity,
        "poll_inbox": poll_inbox,
        "rotate_identity": rotate_identity,
        "dispose_identity": dispose_identity,
    }


def get_autogen_tool_specs() -> list[dict[str, object]]:
    """Return JSON-schema-like tool specs suitable for AutoGen registration."""
    return [
        {
            "name": "create_identity",
            "description": "Create a burner identity with optional email/browser profile.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {"type": "string"},
                    "region": {"type": "string"},
                    "purpose": {"type": ["string", "null"]},
                    "provider": {"type": "string"},
                    "target_domain": {"type": ["string", "null"]},
                    "tags": {"type": "array", "items": {"type": "string"}},
                    "ttl_seconds": {"type": "integer"},
                    "include_browser_profile": {"type": "boolean"},
                    "include_email": {"type": "boolean"},
                    "include_secrets": {"type": "boolean"},
                },
                "required": ["task"],
            },
        },
        {
            "name": "poll_inbox",
            "description": "Poll inbox messages for an identity.",
            "parameters": {
                "type": "object",
                "properties": {
                    "identity_id": {"type": "string"},
                    "limit": {"type": "integer"},
                },
                "required": ["identity_id"],
            },
        },
        {
            "name": "rotate_identity",
            "description": "Rotate an existing identity.",
            "parameters": {
                "type": "object",
                "properties": {
                    "identity_id": {"type": "string"},
                    "reason": {"type": ["string", "null"]},
                    "include_secrets": {"type": "boolean"},
                },
                "required": ["identity_id"],
            },
        },
        {
            "name": "dispose_identity",
            "description": "Dispose an identity.",
            "parameters": {
                "type": "object",
                "properties": {
                    "identity_id": {"type": "string"},
                },
                "required": ["identity_id"],
            },
        },
    ]

