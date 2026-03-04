"""Domain-specific errors for the burner platform."""

from __future__ import annotations


class BurnerError(Exception):
    """Base error type for burner."""


class ValidationError(BurnerError):
    """Raised when input validation fails outside pydantic model validation."""


class ProviderError(BurnerError):
    """Raised when provider operations fail."""


class ProviderRateLimitError(ProviderError):
    """Raised when provider rate limits requests."""


class StorageError(BurnerError):
    """Raised when storage operations fail."""


class NotFoundError(StorageError):
    """Raised when an identity cannot be found."""


class PolicyError(BurnerError):
    """Raised when guardrail policy blocks an operation."""

