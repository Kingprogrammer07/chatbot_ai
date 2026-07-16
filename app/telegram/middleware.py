"""Pyrogram middleware-style helpers used by the bot entry to wire DI/logging."""
from __future__ import annotations

from app.core.logging import logger
from app.core.redis_client import get_redis


async def ping_redis() -> bool:
    try:
        pong = await get_redis().ping()
        return bool(pong)
    except Exception as e:
        logger.error(f"Redis ping failed: {e}")
        return False
