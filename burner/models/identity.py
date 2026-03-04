"""Pydantic models representing burner domain objects."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class IdentityRequest(BaseModel):
    """Input contract for creating an identity."""

    task: str = Field(min_length=1)
    region: str = "US"
    include_email: bool = True
    include_browser_profile: bool = True
    tags: list[str] = Field(default_factory=list)
    purpose: str | None = None
    target_domain: str | None = None
    provider: str = "mailtm"
    ttl_seconds: int = Field(default=3600, ge=60, le=604800)


class PersonaProfile(BaseModel):
    """Synthetic persona used by the identity."""

    full_name: str
    first_name: str
    last_name: str
    username: str
    address: str
    bio: str
    avatar_url: str
    birthdate: str
    seed: int


class BrowserViewport(BaseModel):
    width: int = 1366
    height: int = 768


class BrowserProfile(BaseModel):
    """Serializable browser config used to open contexts later."""

    user_agent: str
    viewport: BrowserViewport
    locale: str
    timezone_id: str


class EmailPublic(BaseModel):
    provider: str
    address: str
    poll_url: str
    note: str | None = None


class EmailSecret(BaseModel):
    provider: str
    address: str
    password: str
    token: str


class IdentityPublic(BaseModel):
    """JSON-safe identity view suitable for persistence and transport."""

    identity_id: UUID = Field(default_factory=uuid4)
    task: str
    region: str
    provider: str
    tags: list[str] = Field(default_factory=list)
    purpose: str | None = None
    target_domain: str | None = None
    status: Literal["active", "disposed"] = "active"
    persona: PersonaProfile
    email: EmailPublic | None = None
    browser_profile: BrowserProfile | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime


class IdentitySecrets(BaseModel):
    """Sensitive identity data kept in memory by default."""

    identity_id: UUID
    email: EmailSecret | None = None


class IdentityBundle(BaseModel):
    """Combined response containing public + optional secret data."""

    public: IdentityPublic
    secrets: IdentitySecrets | None = None


class InboxMessage(BaseModel):
    id: str
    from_address: str
    subject: str | None = None
    preview: str | None = None
    received_at: datetime | None = None


class ProviderStatus(BaseModel):
    name: str
    healthy: bool
    last_error: str | None = None


class GuardrailDecision(BaseModel):
    mode: Literal["off", "warn", "enforce"]
    allowed: bool
    violations: list[str] = Field(default_factory=list)
