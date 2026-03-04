"""In-memory storage backend."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from threading import RLock
from uuid import UUID

from burner.errors import NotFoundError
from burner.models import IdentityPublic, IdentitySecrets
from burner.storage.base import IdentityStorage


class InMemoryStorage(IdentityStorage):
    def __init__(self) -> None:
        self._public: dict[UUID, IdentityPublic] = {}
        self._secrets: dict[UUID, IdentitySecrets] = {}
        self._rotations: dict[UUID, deque[datetime]] = defaultdict(deque)
        self._lock = RLock()

    def save(self, public: IdentityPublic, secrets: IdentitySecrets | None) -> None:
        with self._lock:
            self._public[public.identity_id] = public
            if secrets is not None:
                self._secrets[public.identity_id] = secrets

    def get_public(self, identity_id: UUID) -> IdentityPublic:
        with self._lock:
            public = self._public.get(identity_id)
            if public is None:
                raise NotFoundError(f"identity not found: {identity_id}")
            return public

    def get_secrets(self, identity_id: UUID) -> IdentitySecrets | None:
        with self._lock:
            return self._secrets.get(identity_id)

    def delete(self, identity_id: UUID) -> None:
        with self._lock:
            self._public.pop(identity_id, None)
            self._secrets.pop(identity_id, None)
            self._rotations.pop(identity_id, None)

    def list_expired(self, now: datetime) -> list[UUID]:
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        with self._lock:
            return [identity_id for identity_id, public in self._public.items() if public.expires_at <= now]

    def record_rotation(self, identity_id: UUID, at: datetime) -> None:
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        with self._lock:
            queue = self._rotations[identity_id]
            queue.append(at)
            cutoff = at - timedelta(hours=1)
            while queue and queue[0] < cutoff:
                queue.popleft()

    def rotations_last_hour(self, identity_id: UUID, now: datetime) -> int:
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        with self._lock:
            queue = self._rotations[identity_id]
            cutoff = now - timedelta(hours=1)
            while queue and queue[0] < cutoff:
                queue.popleft()
            return len(queue)

