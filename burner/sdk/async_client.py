"""Asynchronous SDK client."""

from __future__ import annotations

from uuid import UUID

from burner.models import IdentityBundle, IdentityRequest, InboxMessage
from burner.sdk.manager import IdentityManager


class AsyncBurnerClient:
    def __init__(self, manager: IdentityManager | None = None) -> None:
        self.manager = manager or IdentityManager()

    async def create_identity(
        self, request: IdentityRequest, *, include_secrets: bool = False
    ) -> IdentityBundle:
        return await self.manager.acreate_identity(request, include_secrets=include_secrets)

    async def get_identity(self, identity_id: str | UUID, *, include_secrets: bool = False) -> IdentityBundle:
        return await self.manager.aget_identity(identity_id, include_secrets=include_secrets)

    async def poll_inbox(self, identity_id: str | UUID, limit: int = 20) -> list[InboxMessage]:
        return await self.manager.apoll_inbox(identity_id, limit=limit)

    async def rotate_identity(
        self,
        identity_id: str | UUID,
        reason: str | None = None,
        *,
        include_secrets: bool = False,
    ) -> IdentityBundle:
        return await self.manager.arotate_identity(
            identity_id,
            reason=reason,
            include_secrets=include_secrets,
        )

    async def dispose_identity(self, identity_id: str | UUID) -> None:
        await self.manager.adispose_identity(identity_id)

