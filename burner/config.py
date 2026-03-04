"""Runtime configuration for burner."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class BurnerSettings(BaseSettings):
    """Configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="BURNER_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    default_region: str = "US"
    default_provider: str = "mailtm"
    default_ttl_seconds: int = 3600
    cleanup_interval_seconds: int = 60

    guardrail_mode: Literal["off", "warn", "enforce"] = "warn"
    allowed_target_domains: list[str] = Field(default_factory=list)
    allowed_purposes: list[str] = Field(default_factory=list)
    max_identity_ttl_seconds: int = 86400
    max_rotations_per_hour: int = 10

    service_api_key: str | None = None
    service_rate_limit_per_minute: int = 120

    encrypted_storage_key: str | None = None
    encrypted_storage_path: str = ".burner_store.enc"

    provider_fallback_order: list[str] = Field(default_factory=lambda: ["mailtm", "stub"])


@lru_cache(maxsize=1)
def get_settings() -> BurnerSettings:
    """Return cached settings instance."""
    return BurnerSettings()

