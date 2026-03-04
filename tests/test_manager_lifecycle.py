from __future__ import annotations

from burner.config import BurnerSettings
from burner.models import IdentityRequest
from burner.providers.email import EmailProviderRegistry, StubEmailProvider
from burner.sdk.manager import IdentityManager
from burner.storage import InMemoryStorage


def _manager() -> IdentityManager:
    settings = BurnerSettings(
        default_provider="stub",
        provider_fallback_order=["stub"],
        guardrail_mode="warn",
    )
    registry = EmailProviderRegistry()
    registry.register(StubEmailProvider())
    return IdentityManager(settings=settings, storage=InMemoryStorage(), provider_registry=registry)


def test_create_poll_rotate_dispose_flow() -> None:
    manager = _manager()
    created = manager.create_identity(IdentityRequest(task="qa"), include_secrets=True)
    assert created.public.email is not None
    assert created.secrets is not None

    messages = manager.poll_inbox(str(created.public.identity_id))
    assert len(messages) >= 1

    rotated = manager.rotate_identity(str(created.public.identity_id), reason="test", include_secrets=True)
    assert rotated.public.identity_id != created.public.identity_id

    manager.dispose_identity(str(rotated.public.identity_id))
