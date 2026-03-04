"""SDK entrypoints."""

from __future__ import annotations

from burner.models import IdentityBundle, IdentityRequest, InboxMessage
from burner.sdk.async_client import AsyncBurnerClient
from burner.sdk.client import BurnerClient
from burner.sdk.manager import IdentityManager

_default_sync_client = BurnerClient()
_default_async_client = AsyncBurnerClient(_default_sync_client.manager)


def create_identity(request: IdentityRequest, *, include_secrets: bool = False) -> IdentityBundle:
    return _default_sync_client.create_identity(request, include_secrets=include_secrets)


def get_identity(identity_id: str, *, include_secrets: bool = False) -> IdentityBundle:
    return _default_sync_client.get_identity(identity_id, include_secrets=include_secrets)


def poll_inbox(identity_id: str, limit: int = 20) -> list[InboxMessage]:
    return _default_sync_client.poll_inbox(identity_id, limit=limit)


def rotate_identity(
    identity_id: str,
    reason: str | None = None,
    *,
    include_secrets: bool = False,
) -> IdentityBundle:
    return _default_sync_client.rotate_identity(
        identity_id,
        reason=reason,
        include_secrets=include_secrets,
    )


def dispose_identity(identity_id: str) -> None:
    _default_sync_client.dispose_identity(identity_id)


async def acreate_identity(request: IdentityRequest, *, include_secrets: bool = False) -> IdentityBundle:
    return await _default_async_client.create_identity(request, include_secrets=include_secrets)


async def aget_identity(identity_id: str, *, include_secrets: bool = False) -> IdentityBundle:
    return await _default_async_client.get_identity(identity_id, include_secrets=include_secrets)


async def apoll_inbox(identity_id: str, limit: int = 20) -> list[InboxMessage]:
    return await _default_async_client.poll_inbox(identity_id, limit=limit)


async def arotate_identity(
    identity_id: str,
    reason: str | None = None,
    *,
    include_secrets: bool = False,
) -> IdentityBundle:
    return await _default_async_client.rotate_identity(
        identity_id,
        reason=reason,
        include_secrets=include_secrets,
    )


async def adispose_identity(identity_id: str) -> None:
    await _default_async_client.dispose_identity(identity_id)


__all__ = [
    "AsyncBurnerClient",
    "BurnerClient",
    "IdentityManager",
    "create_identity",
    "get_identity",
    "poll_inbox",
    "rotate_identity",
    "dispose_identity",
    "acreate_identity",
    "aget_identity",
    "apoll_inbox",
    "arotate_identity",
    "adispose_identity",
]

