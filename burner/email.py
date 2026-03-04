"""Legacy email helper wrappers."""

from __future__ import annotations

from typing import Any

from burner.providers.email import EmailProviderRegistry, MailTmProvider, StubEmailProvider


def create_disposable_email(username_base: str, provider: str = "mailtm") -> dict[str, Any]:
    """Backward-compatible convenience wrapper.

    New code should use `IdentityManager` and provider plugins directly.
    """
    registry = EmailProviderRegistry()
    registry.register(MailTmProvider())
    registry.register(StubEmailProvider())

    resolved = registry.resolve_order(provider, ["stub"])
    last_error: Exception | None = None
    for candidate in resolved:
        try:
            public, secret = candidate.create_account(username_base)
            payload = public.model_dump(mode="json")
            payload["token"] = secret.token
            payload["password"] = secret.password
            return payload
        except Exception as exc:
            last_error = exc
            continue

    if last_error:
        raise last_error
    raise RuntimeError("unable to create disposable email")
