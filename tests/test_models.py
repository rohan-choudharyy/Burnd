from __future__ import annotations

from datetime import datetime, timedelta, timezone

from burner.models import IdentityPublic, IdentityRequest
from burner.persona import generate_persona_profile


def test_identity_request_defaults() -> None:
    request = IdentityRequest(task="qa signup")
    assert request.include_email is True
    assert request.include_browser_profile is True
    assert request.provider == "mailtm"


def test_identity_public_json_serializable() -> None:
    persona = generate_persona_profile("qa signup", "US")
    now = datetime.now(timezone.utc)
    identity = IdentityPublic(
        task="qa signup",
        region="US",
        provider="stub",
        persona=persona,
        created_at=now,
        expires_at=now + timedelta(hours=1),
    )
    payload = identity.model_dump(mode="json")
    assert payload["task"] == "qa signup"
    assert "identity_id" in payload
