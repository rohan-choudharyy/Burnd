from __future__ import annotations

from burner.models import IdentityRequest
from burner.security.guardrails import GuardrailPolicy, evaluate_request


def test_guardrail_enforce_blocks_disallowed_purpose() -> None:
    policy = GuardrailPolicy(mode="enforce", allowed_purposes=("qa",))
    request = IdentityRequest(task="test", purpose="growth")
    decision = evaluate_request(request, policy)
    assert decision.allowed is False
    assert decision.violations


def test_guardrail_warn_allows_with_violations() -> None:
    policy = GuardrailPolicy(mode="warn", allowed_purposes=("qa",))
    request = IdentityRequest(task="test", purpose="growth")
    decision = evaluate_request(request, policy)
    assert decision.allowed is True
    assert decision.violations
