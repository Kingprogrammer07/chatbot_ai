"""Per-user session state stored in Redis. Cheap, ephemeral."""
from __future__ import annotations

import json
import time
from typing import Any

from app.core.config import get_settings
from app.core.redis_client import (
    get_redis,
    history_key,
    ratelimit_key,
    session_key,
)
from app.services.ai.language import Language

HISTORY_LIMIT = 6  # last N turns kept (user+bot interleaved)


class SessionService:
    def __init__(self) -> None:
        self._settings = get_settings()

    async def load(self, user_id: int) -> dict[str, Any]:
        redis = get_redis()
        raw = await redis.get(session_key(user_id))
        if not raw:
            return {}
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {}

    async def save(self, user_id: int, state: dict[str, Any]) -> None:
        redis = get_redis()
        await redis.set(
            session_key(user_id),
            json.dumps(state, default=str),
            ex=self._settings.REDIS_SESSION_TTL,
        )

    async def update(self, user_id: int, **patch: Any) -> dict[str, Any]:
        state = await self.load(user_id)
        state.update(patch)
        await self.save(user_id, state)
        return state

    async def get_language(self, user_id: int) -> Language | None:
        state = await self.load(user_id)
        lang = state.get("lang")
        if lang:
            try:
                return Language(lang)
            except ValueError:
                return None
        return None

    async def set_language(self, user_id: int, language: Language) -> None:
        await self.update(user_id, lang=language.value)

    async def is_introduced(self, user_id: int) -> bool:
        state = await self.load(user_id)
        return bool(state.get("is_introduced", False))

    async def mark_introduced(self, user_id: int) -> None:
        await self.update(user_id, is_introduced=True)

    async def append_history(self, user_id: int, role: str, text: str) -> None:
        """Push a turn onto the per-user conversation log (Redis list, capped + TTL)."""
        if not text:
            return
        redis = get_redis()
        key = history_key(user_id)
        entry = json.dumps(
            {"role": role, "text": text[:1000], "ts": int(time.time())}
        )
        try:
            await redis.rpush(key, entry)
            await redis.ltrim(key, -HISTORY_LIMIT, -1)
            await redis.expire(key, self._settings.REDIS_SESSION_TTL)
        except Exception:
            pass

    async def get_history(
        self, user_id: int, limit: int = HISTORY_LIMIT
    ) -> list[dict[str, Any]]:
        """Returns oldest → newest. Each item: {role, text, ts}."""
        redis = get_redis()
        key = history_key(user_id)
        try:
            raw = await redis.lrange(key, -limit, -1)
        except Exception:
            return []
        out: list[dict[str, Any]] = []
        for item in raw or []:
            try:
                out.append(json.loads(item))
            except json.JSONDecodeError:
                continue
        return out

    async def clear_history(self, user_id: int) -> None:
        redis = get_redis()
        try:
            await redis.delete(history_key(user_id))
        except Exception:
            pass

    async def hit_rate_limit(self, user_id: int) -> bool:
        """Increments per-minute counter; returns True if over the cap."""
        redis = get_redis()
        key = ratelimit_key(user_id)
        try:
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, 60)
            return int(count) > self._settings.MAX_MESSAGES_PER_MINUTE
        except Exception:
            return False
