from __future__ import annotations

from burner.security.redaction import redact_value


def test_redacts_sensitive_keys() -> None:
    payload = {"token": "abc", "nested": {"password": "xyz", "safe": "ok"}}
    redacted = redact_value(payload)
    assert redacted["token"] == "***REDACTED***"
    assert redacted["nested"]["password"] == "***REDACTED***"
    assert redacted["nested"]["safe"] == "ok"

