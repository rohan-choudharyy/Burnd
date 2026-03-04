"""Structured logging configuration."""

from __future__ import annotations

import logging
import sys
from typing import Any, cast

import structlog

_CONFIGURED = False


def configure_logging() -> None:
    """Configure standard and structlog logging once per process."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.INFO,
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    _CONFIGURED = True


def get_logger(**bound_values: Any) -> structlog.stdlib.BoundLogger:
    """Return a structured logger with optional bound values."""
    configure_logging()
    return cast(structlog.stdlib.BoundLogger, structlog.get_logger("burner").bind(**bound_values))
