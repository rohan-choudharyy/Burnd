"""Encrypted file-backed storage backend."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from cryptography.fernet import Fernet

from burner.errors import NotFoundError, StorageError
from burner.models import IdentityPublic, IdentitySecrets
from burner.storage.base import IdentityStorage


class EncryptedFileStorage(IdentityStorage):
    """Simple encrypted persistence for public/secrets payloads."""

    def __init__(self, file_path: str, key: str) -> None:
        self._path = Path(file_path)
        self._fernet = Fernet(key.encode("utf-8"))

    def _read_payload(self) -> dict[str, dict[str, Any]]:
        if not self._path.exists():
            return {"public": {}, "secrets": {}, "rotations": {}}
        raw = self._path.read_bytes()
        if not raw:
            return {"public": {}, "secrets": {}, "rotations": {}}
        try:
            decrypted = self._fernet.decrypt(raw)
        except Exception as exc:  # pragma: no cover - cryptography internals
            raise StorageError("failed to decrypt storage payload") from exc
        data = json.loads(decrypted.decode("utf-8"))
        return {
            "public": data.get("public", {}),
            "secrets": data.get("secrets", {}),
            "rotations": data.get("rotations", {}),
        }

    def _write_payload(self, payload: dict[str, dict[str, Any]]) -> None:
        serialized = json.dumps(payload, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        encrypted = self._fernet.encrypt(serialized)
        self._path.write_bytes(encrypted)

    def save(self, public: IdentityPublic, secrets: IdentitySecrets | None) -> None:
        payload = self._read_payload()
        key = str(public.identity_id)
        payload["public"][key] = public.model_dump(mode="json")
        if secrets is not None:
            payload["secrets"][key] = secrets.model_dump(mode="json")
        self._write_payload(payload)

    def get_public(self, identity_id: UUID) -> IdentityPublic:
        payload = self._read_payload()
        key = str(identity_id)
        raw = payload["public"].get(key)
        if raw is None:
            raise NotFoundError(f"identity not found: {identity_id}")
        return IdentityPublic.model_validate(raw)

    def get_secrets(self, identity_id: UUID) -> IdentitySecrets | None:
        payload = self._read_payload()
        key = str(identity_id)
        raw = payload["secrets"].get(key)
        if raw is None:
            return None
        return IdentitySecrets.model_validate(raw)

    def delete(self, identity_id: UUID) -> None:
        payload = self._read_payload()
        key = str(identity_id)
        payload["public"].pop(key, None)
        payload["secrets"].pop(key, None)
        payload["rotations"].pop(key, None)
        self._write_payload(payload)

    def list_expired(self, now: datetime) -> list[UUID]:
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        payload = self._read_payload()
        expired: list[UUID] = []
        for key, data in payload["public"].items():
            identity = IdentityPublic.model_validate(data)
            if identity.expires_at <= now:
                expired.append(UUID(key))
        return expired

    def record_rotation(self, identity_id: UUID, at: datetime) -> None:
        payload = self._read_payload()
        key = str(identity_id)
        rotations: list[str] = payload["rotations"].setdefault(key, [])
        rotations.append(at.isoformat())
        self._write_payload(payload)

    def rotations_last_hour(self, identity_id: UUID, now: datetime) -> int:
        payload = self._read_payload()
        key = str(identity_id)
        records: list[str] = payload["rotations"].get(key, [])
        cutoff_dt = now.replace(tzinfo=timezone.utc) if now.tzinfo is None else now
        cutoff = cutoff_dt.timestamp() - 3600
        valid = [entry for entry in records if datetime.fromisoformat(entry).timestamp() >= cutoff]
        payload["rotations"][key] = valid
        self._write_payload(payload)
        return len(valid)
