"""Loguru config — file rotation, JSON in prod, no PII."""
from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger as _logger

from app.core.config import get_settings

_configured = False


def configure_logging() -> None:
    global _configured
    if _configured:
        return
    settings = get_settings()
    log_dir = Path(settings.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)

    _logger.remove()

    fmt_console = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level:<8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )

    _logger.add(
        sys.stderr,
        level=settings.LOG_LEVEL,
        format=fmt_console,
        backtrace=settings.DEBUG,
        diagnose=settings.DEBUG,
        enqueue=True,
    )

    _logger.add(
        log_dir / "app.log",
        level=settings.LOG_LEVEL,
        rotation="50 MB",
        retention="14 days",
        compression="zip",
        serialize=settings.LOG_JSON,
        enqueue=True,
        backtrace=False,
        diagnose=False,
    )

    _logger.add(
        log_dir / "error.log",
        level="ERROR",
        rotation="50 MB",
        retention="30 days",
        compression="zip",
        serialize=settings.LOG_JSON,
        enqueue=True,
    )

    _configured = True


configure_logging()
logger = _logger
