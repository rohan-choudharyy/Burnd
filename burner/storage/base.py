"""Storage interfaces for identity lifecycle management."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from burner.models import IdentityPublic, IdentitySecrets


class IdentityStorage(ABC):
    @abstractmethod
    def save(self, public: IdentityPublic, secrets: IdentitySecrets | None) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_public(self, identity_id: UUID) -> IdentityPublic:
        raise NotImplementedError

    @abstractmethod
    def get_secrets(self, identity_id: UUID) -> IdentitySecrets | None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, identity_id: UUID) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_expired(self, now: datetime) -> list[UUID]:
        raise NotImplementedError

    @abstractmethod
    def record_rotation(self, identity_id: UUID, at: datetime) -> None:
        raise NotImplementedError

    @abstractmethod
    def rotations_last_hour(self, identity_id: UUID, now: datetime) -> int:
        raise NotImplementedError

