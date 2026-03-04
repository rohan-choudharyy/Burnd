from __future__ import annotations

from burner.persona import generate_persona_profile


def test_persona_deterministic_for_task() -> None:
    a = generate_persona_profile("signup-validation", "US")
    b = generate_persona_profile("signup-validation", "US")
    assert a.username == b.username
    assert a.seed == b.seed

