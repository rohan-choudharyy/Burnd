"""Guardrail policy evaluation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from burner.models import GuardrailDecision, IdentityRequest


GuardrailMode = Literal["off", "warn", "enforce"]


@dataclass(frozen=True)
class GuardrailPolicy:
    mode: GuardrailMode = "warn"
    allowed_target_domains: tuple[str, ...] = ()
    allowed_purposes: tuple[str, ...] = ()
    max_identity_ttl_seconds: int = 86400
    max_rotations_per_hour: int = 10


def evaluate_request(request: IdentityRequest, policy: GuardrailPolicy) -> GuardrailDecision:
    """Evaluate create request against configured policy."""
    if policy.mode == "off":
        return GuardrailDecision(mode="off", allowed=True, violations=[])

    violations: list[str] = []

    if request.ttl_seconds > policy.max_identity_ttl_seconds:
        violations.append(
            f"ttl_seconds exceeds policy max ({request.ttl_seconds} > {policy.max_identity_ttl_seconds})"
        )

    if policy.allowed_purposes and (not request.purpose or request.purpose not in policy.allowed_purposes):
        violations.append("purpose is not in allowlist")

    if (
        policy.allowed_target_domains
        and request.target_domain
        and request.target_domain not in policy.allowed_target_domains
    ):
        violations.append("target_domain is not in allowlist")

    allowed = not violations or policy.mode == "warn"
    return GuardrailDecision(mode=policy.mode, allowed=allowed, violations=violations)

