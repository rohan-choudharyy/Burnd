"""mail.tm provider implementation with retries and collision handling."""

from __future__ import annotations

import secrets
import time
from datetime import datetime, timezone
from typing import Any

import httpx

from burner.errors import ProviderError, ProviderRateLimitError
from burner.models import EmailPublic, EmailSecret, InboxMessage, ProviderStatus
from burner.providers.email.base import EmailProvider


class MailTmProvider(EmailProvider):
    def __init__(self, base_url: str = "https://api.mail.tm", timeout_seconds: float = 15.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds
        self._last_error: str | None = None

    @property
    def name(self) -> str:
        return "mailtm"

    def _client(self) -> httpx.Client:
        return httpx.Client(timeout=self._timeout, headers={"accept": "application/json"})

    def _domain(self, client: httpx.Client) -> str:
        response = client.get(f"{self._base_url}/domains")
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        domains = payload.get("hydra:member", [])
        if not domains:
            raise ProviderError("mailtm returned no domains")
        return str(domains[0]["domain"])

    def create_account(self, username_hint: str) -> tuple[EmailPublic, EmailSecret]:
        username_base = username_hint.strip().lower().replace(" ", "-")
        with self._client() as client:
            domain = self._domain(client)
            for attempt in range(1, 6):
                suffix = "" if attempt == 1 else f"-{secrets.token_hex(2)}"
                address = f"{username_base}{suffix}@{domain}"
                password = f"Tmp!{secrets.token_urlsafe(12)}"
                try:
                    response = client.post(
                        f"{self._base_url}/accounts",
                        json={"address": address, "password": password},
                    )
                    if response.status_code == 429:
                        raise ProviderRateLimitError("mailtm rate limit during account create")
                    if response.status_code in {409, 422}:
                        # Collision or invalid combo; retry with a new suffix.
                        if attempt < 5:
                            time.sleep(0.2 * attempt)
                            continue
                        raise ProviderError(f"mailtm rejected account create: {response.text}")
                    response.raise_for_status()

                    token_response = client.post(
                        f"{self._base_url}/token",
                        json={"address": address, "password": password},
                    )
                    if token_response.status_code == 429:
                        raise ProviderRateLimitError("mailtm rate limit during token create")
                    token_response.raise_for_status()
                    token = token_response.json()["token"]

                    public = EmailPublic(
                        provider=self.name,
                        address=address,
                        poll_url=f"{self._base_url}/messages",
                        note="Use bearer token from secret payload",
                    )
                    secret = EmailSecret(
                        provider=self.name,
                        address=address,
                        password=password,
                        token=token,
                    )
                    self._last_error = None
                    return public, secret
                except ProviderRateLimitError:
                    self._last_error = "rate_limited"
                    raise
                except httpx.HTTPError as exc:
                    self._last_error = str(exc)
                    if attempt < 5:
                        time.sleep(0.25 * attempt)
                        continue
                    raise ProviderError("mailtm account creation failed") from exc

        raise ProviderError("mailtm account creation exhausted retries")

    def poll_messages(self, secret: EmailSecret, limit: int = 20) -> list[InboxMessage]:
        headers = {"Authorization": f"Bearer {secret.token}", "accept": "application/json"}
        with self._client() as client:
            response = client.get(f"{self._base_url}/messages", headers=headers)
            if response.status_code == 429:
                self._last_error = "rate_limited"
                raise ProviderRateLimitError("mailtm rate limit during inbox poll")
            response.raise_for_status()
            payload = response.json()
            members = payload.get("hydra:member", [])[:limit]
            messages: list[InboxMessage] = []
            for item in members:
                sender = item.get("from", {}).get("address", "unknown")
                intro = item.get("intro")
                subject = item.get("subject")
                created_at_raw = item.get("createdAt")
                created_at = None
                if isinstance(created_at_raw, str):
                    try:
                        created_at = datetime.fromisoformat(created_at_raw.replace("Z", "+00:00"))
                    except ValueError:
                        created_at = datetime.now(timezone.utc)
                messages.append(
                    InboxMessage(
                        id=item.get("id", ""),
                        from_address=sender,
                        subject=subject,
                        preview=intro,
                        received_at=created_at,
                    )
                )
            self._last_error = None
            return messages

    def delete_account(self, secret: EmailSecret) -> bool:
        # mail.tm does not expose a stable delete endpoint for free inboxes. Treat dispose as best effort.
        _ = secret
        return True

    def status(self) -> ProviderStatus:
        return ProviderStatus(name=self.name, healthy=self._last_error is None, last_error=self._last_error)
