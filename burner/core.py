"""Compatibility API layer.

This module keeps the original `create_identity(task, include_browser=...)`
signature available while routing all lifecycle operations through the new SDK.
"""

from __future__ import annotations

import warnings
from typing import Any

from burner.models import IdentityRequest
from burner.sdk import create_identity as create_identity_bundle


def create_identity(task: str, include_browser: bool = True) -> dict[str, Any]:
    """Backward-compatible identity creator.

    Returns a JSON-serializable dict and never includes non-serializable
    Playwright objects in the payload.
    """
    warnings.warn(
        "core.create_identity is deprecated; use burner.sdk.create_identity with IdentityRequest.",
        DeprecationWarning,
        stacklevel=2,
    )
    request = IdentityRequest(
        task=task,
        include_email=True,
        include_browser_profile=include_browser,
    )
    bundle = create_identity_bundle(request, include_secrets=True)
    payload: dict[str, Any] = {
        "identity_id": str(bundle.public.identity_id),
        "task": bundle.public.task,
        "persona": bundle.public.persona.model_dump(mode="json"),
        "timestamp": bundle.public.created_at.isoformat(),
        "expires_at": bundle.public.expires_at.isoformat(),
        "email": bundle.public.email.model_dump(mode="json") if bundle.public.email else None,
    }
    if bundle.secrets and bundle.secrets.email and payload["email"] is not None:
        payload["email"]["token"] = bundle.secrets.email.token
        payload["email"]["password"] = bundle.secrets.email.password
    if bundle.public.browser_profile:
        payload["browser_profile"] = bundle.public.browser_profile.model_dump(mode="json")
    return payload
