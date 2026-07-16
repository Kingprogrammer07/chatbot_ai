"""Per-IP rate limiter for the FastAPI panel. Redis-backed sliding-second window."""
from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import logger
from app.core.redis_client import get_redis


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Counts requests per IP per minute. Returns 429 when over the cap.

    Skips /health, /, /ws/* (WS auth handled separately) and OPTIONS preflights.
    """

    EXEMPT_PREFIXES = ("/health", "/ws", "/")
    KEY_PREFIX = "api_ratelimit:"

    def __init__(self, app, *, max_per_minute: int = 120) -> None:
        super().__init__(app)
        self.max_per_minute = max_per_minute

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable]
    ):
        path = request.url.path
        if request.method == "OPTIONS" or path == "/" or path == "/health" or path.startswith("/ws"):
            return await call_next(request)

        client = request.client.host if request.client else "unknown"
        key = f"{self.KEY_PREFIX}{client}"
        try:
            redis = get_redis()
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, 60)
            if int(count) > self.max_per_minute:
                return JSONResponse(
                    status_code=429,
                    content={"code": "rate_limited", "message": "Too many requests"},
                )
        except Exception as e:
            logger.warning(f"rate limit check skipped: {e}")
        return await call_next(request)


def install_rate_limit(app, *, max_per_minute: int = 120) -> None:
    app.add_middleware(RateLimitMiddleware, max_per_minute=max_per_minute)
