"""Email provider contract."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod

from burner.models import EmailPublic, EmailSecret, InboxMessage, ProviderStatus


class EmailProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def create_account(self, username_hint: str) -> tuple[EmailPublic, EmailSecret]:
        raise NotImplementedError

    @abstractmethod
    def poll_messages(self, secret: EmailSecret, limit: int = 20) -> list[InboxMessage]:
        raise NotImplementedError

    @abstractmethod
    def delete_account(self, secret: EmailSecret) -> bool:
        raise NotImplementedError

    @abstractmethod
    def status(self) -> ProviderStatus:
        raise NotImplementedError

    async def acreate_account(self, username_hint: str) -> tuple[EmailPublic, EmailSecret]:
        return await asyncio.to_thread(self.create_account, username_hint)

    async def apoll_messages(self, secret: EmailSecret, limit: int = 20) -> list[InboxMessage]:
        return await asyncio.to_thread(self.poll_messages, secret, limit)

    async def adelete_account(self, secret: EmailSecret) -> bool:
        return await asyncio.to_thread(self.delete_account, secret)

