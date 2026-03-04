"""Top-level public exports for burner."""

from burner.browser_manager import get_browser_manager, open_browser_context
from burner.core import create_identity
from burner.email import create_disposable_email
from burner.models import (
    BrowserProfile,
    EmailPublic,
    EmailSecret,
    GuardrailDecision,
    IdentityBundle,
    IdentityPublic,
    IdentityRequest,
    IdentitySecrets,
    InboxMessage,
    PersonaProfile,
    ProviderStatus,
)
from burner.persona import generate_persona, generate_persona_profile
from burner.sdk import (
    AsyncBurnerClient,
    BurnerClient,
    IdentityManager,
    acreate_identity,
    adispose_identity,
    aget_identity,
    apoll_inbox,
    arotate_identity,
    create_identity as sdk_create_identity,
    dispose_identity,
    get_identity,
    poll_inbox,
    rotate_identity,
)

__all__ = [
    "AsyncBurnerClient",
    "BrowserProfile",
    "BurnerClient",
    "EmailPublic",
    "EmailSecret",
    "GuardrailDecision",
    "IdentityBundle",
    "IdentityManager",
    "IdentityPublic",
    "IdentityRequest",
    "IdentitySecrets",
    "InboxMessage",
    "PersonaProfile",
    "ProviderStatus",
    "acreate_identity",
    "adispose_identity",
    "aget_identity",
    "apoll_inbox",
    "arotate_identity",
    "create_disposable_email",
    "create_identity",
    "dispose_identity",
    "generate_persona",
    "generate_persona_profile",
    "get_browser_manager",
    "get_identity",
    "open_browser_context",
    "poll_inbox",
    "rotate_identity",
    "sdk_create_identity",
]
