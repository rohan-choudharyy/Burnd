"""Secret redaction utilities for logs and API payloads."""

from __future__ import annotations

from typing import Any


SENSITIVE_KEYS = {"password", "token", "authorization", "api_key", "secret", "secrets"}


def redact_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: ("***REDACTED***" if k.lower() in SENSITIVE_KEYS else redact_value(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    return value

