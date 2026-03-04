"""Synchronous SDK client."""

from __future__ import annotations

from uuid import UUID

from burner.models import IdentityBundle, IdentityRequest, InboxMessage
from burner.sdk.manager import IdentityManager


class BurnerClient:
    def __init__(self, manager: IdentityManager | None = None) -> None:
        self.manager = manager or IdentityManager()

    def create_identity(self, request: IdentityRequest, *, include_secrets: bool = False) -> IdentityBundle:
        return self.manager.create_identity(request, include_secrets=include_secrets)

    def get_identity(self, identity_id: str | UUID, *, include_secrets: bool = False) -> IdentityBundle:
        return self.manager.get_identity(identity_id, include_secrets=include_secrets)

    def poll_inbox(self, identity_id: str | UUID, limit: int = 20) -> list[InboxMessage]:
        return self.manager.poll_inbox(identity_id, limit=limit)

    def rotate_identity(
        self,
        identity_id: str | UUID,
        reason: str | None = None,
        *,
        include_secrets: bool = False,
    ) -> IdentityBundle:
        return self.manager.rotate_identity(identity_id, reason=reason, include_secrets=include_secrets)

    def dispose_identity(self, identity_id: str | UUID) -> None:
        self.manager.dispose_identity(identity_id)

