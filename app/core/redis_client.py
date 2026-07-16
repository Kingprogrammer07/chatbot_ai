"""Async Redis client + key helpers (prefixes per spec §12)."""
from __future__ import annotations

from typing import Final

from redis.asyncio import ConnectionPool, Redis

from app.core.config import get_settings

_settings = get_settings()

_pool = ConnectionPool.from_url(
    _settings.REDIS_URL,
    decode_responses=True,
    max_connections=50,
    # Bound every call so a Redis outage adds ~2s (then callers degrade open)
    # instead of stalling the message hot path on the OS TCP timeout.
    socket_connect_timeout=2.0,
    socket_timeout=2.0,
    socket_keepalive=True,
    health_check_interval=30,
    retry_on_timeout=True,
)


def get_redis() -> Redis:
    return Redis(connection_pool=_pool)


# Key prefixes (cluster-friendly per spec)
class Keys:
    SESSION: Final[str] = "session:{user_id}"
    HISTORY: Final[str] = "session:{user_id}:history"
    PENDING_MSG: Final[str] = "pending:msg:{group_msg_id}"
    RATE_LIMIT: Final[str] = "ratelimit:{user_id}"
    EMBED_CACHE: Final[str] = "embed:{text_hash}"
    BOT_STATUS: Final[str] = "bot:status"
    SEND_PAUSE: Final[str] = "bot:send_pause"
    GROUP_SYNC: Final[str] = "group:sync:{group_id}"


# Pub/sub channels
class Channels:
    PENDING_NEW: Final[str] = "mc:pending:new"
    PENDING_ANSWERED: Final[str] = "mc:pending:answered"


def session_key(user_id: int) -> str:
    return Keys.SESSION.format(user_id=user_id)


def history_key(user_id: int) -> str:
    return Keys.HISTORY.format(user_id=user_id)


def pending_msg_key(group_msg_id: int) -> str:
    return Keys.PENDING_MSG.format(group_msg_id=group_msg_id)


def ratelimit_key(user_id: int) -> str:
    return Keys.RATE_LIMIT.format(user_id=user_id)


def embed_cache_key(text_hash: str) -> str:
    return Keys.EMBED_CACHE.format(text_hash=text_hash)


def group_sync_key(group_id: int) -> str:
    return Keys.GROUP_SYNC.format(group_id=group_id)


async def publish(channel: str, payload: str) -> int:
    """Returns receiver count. Wraps Redis PUBLISH for the panel WS bridge."""
    redis = get_redis()
    return int(await redis.publish(channel, payload))
