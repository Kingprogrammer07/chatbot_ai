"""SendGuard — account-wide flood control for every outbound Telegram send.

The userbot runs on a REAL account, so it must behave within Telegram's limits or
risk a ban. Every message the bot sends (user replies, admin-group notifications)
goes through one shared SendGuard, which:

  * throttles the global send rate — one send at a time, spaced by SEND_RATE_PER_SEC;
  * honours FloodWait / SlowmodeWait by waiting the demanded time and retrying,
    instead of hammering the API (ignoring FloodWait is a top ban cause);
  * trips a circuit breaker on PeerFlood — pauses ALL sending for a cooldown and
    alerts the admin group once (PeerFlood = Telegram thinks we are spamming);
  * adds a human-like "typing…" action + short delay before replying, so answers
    don't fire back at machine speed;
  * silently drops sends to peers that blocked us / deactivated, without retrying.

Degrades open: if Redis is unavailable the breaker check is skipped and sending
continues. Nothing here raises to the caller — failures return None and are logged.
"""
from __future__ import annotations

import asyncio
import random
import time
from collections.abc import Awaitable, Callable
from contextlib import suppress
from typing import TypeVar

from pyrogram.enums import ChatAction
from pyrogram.errors import (
    ChatWriteForbidden,
    FloodWait,
    InputUserDeactivated,
    PeerFlood,
    PeerIdInvalid,
    SlowmodeWait,
    UserDeactivated,
    UserDeactivatedBan,
    UserIsBlocked,
)

from app.core.config import Settings
from app.core.logging import logger
from app.core.redis_client import Keys, get_redis

T = TypeVar("T")

# Peer-level errors that will never succeed on retry — drop the send, don't wait.
_TERMINAL_PEER_ERRORS = (
    UserIsBlocked,
    UserDeactivated,
    UserDeactivatedBan,
    InputUserDeactivated,
    PeerIdInvalid,
    ChatWriteForbidden,
)

_CHARS_PER_SEC = 25.0  # approximate human typing speed for the pre-reply delay


class SendGuard:
    def __init__(
        self,
        settings: Settings,
        *,
        client: object | None = None,
        admin_group_id: int | None = None,
    ) -> None:
        self._s = settings
        self._client = client
        self._admin_group_id = admin_group_id
        self._min_interval = 1.0 / max(settings.SEND_RATE_PER_SEC, 0.1)
        self._lock = asyncio.Lock()
        self._next_slot = 0.0
        # Cache the breaker state so a Redis outage can't add latency to every send.
        self._pause_checked_at = 0.0
        self._pause_state = False
        self._pause_cache_ttl = 5.0

    # --- public API -----------------------------------------------------------

    async def send(
        self,
        coro_factory: Callable[[], Awaitable[T]],
        *,
        chat_id: int | None = None,
        label: str = "send",
    ) -> T | None:
        """Run one send through the throttle + flood-control retry loop.

        ``coro_factory`` must build a FRESH awaitable each call (it may be retried).
        Returns the send's result, or None if it was skipped / dropped / failed.
        """
        if await self._paused():
            logger.warning(f"[send_guard] paused (circuit open) — skip {label} chat={chat_id}")
            return None

        await self._throttle()

        for attempt in range(1, self._s.SEND_MAX_RETRIES + 1):
            try:
                return await coro_factory()
            except FloodWait as ex:
                wait = int(getattr(ex, "value", 0) or 0)
                if wait > self._s.SEND_MAX_FLOODWAIT:
                    logger.error(f"[send_guard] FloodWait {wait}s exceeds cap — drop {label}")
                    return None
                logger.warning(f"[send_guard] FloodWait {wait}s ({label}, try {attempt})")
                await asyncio.sleep(wait + 2)
            except SlowmodeWait as ex:
                wait = int(getattr(ex, "value", 0) or 0)
                logger.warning(f"[send_guard] SlowmodeWait {wait}s ({label})")
                await asyncio.sleep(wait + 1)
            except PeerFlood:
                logger.error(f"[send_guard] PeerFlood on {label} — tripping circuit breaker")
                await self._trip()
                return None
            except _TERMINAL_PEER_ERRORS as ex:
                logger.info(f"[send_guard] terminal peer error on {label}: {type(ex).__name__}")
                return None
            except Exception as ex:  # noqa: BLE001 — never surface send errors to users
                logger.error(f"[send_guard] send failed ({label}): {ex}")
                return None

        logger.error(f"[send_guard] gave up after {self._s.SEND_MAX_RETRIES} retries ({label})")
        return None

    async def reply(self, client: object, message: object, text: str, **kwargs: object) -> object | None:
        """Human-paced reply to a user message: typing action + delay, then throttled send."""
        chat_id = message.chat.id  # type: ignore[attr-defined]
        await self._human_pause(client, chat_id, len(text or ""))
        return await self.send(
            lambda: message.reply_text(text, disable_web_page_preview=True, **kwargs),  # type: ignore[attr-defined]
            chat_id=chat_id,
            label="reply",
        )

    async def send_message(
        self, client: object, chat_id: int, text: str, **kwargs: object
    ) -> object | None:
        """Throttled ``client.send_message`` (used for admin-group notifications)."""
        return await self.send(
            lambda: client.send_message(chat_id=chat_id, text=text, **kwargs),  # type: ignore[attr-defined]
            chat_id=chat_id,
            label="send_message",
        )

    async def is_paused(self) -> bool:
        """True while the PeerFlood circuit breaker is open (for /status reporting)."""
        return await self._paused()

    # --- internals ------------------------------------------------------------

    async def _throttle(self) -> None:
        """Serialize sends and space them by at least ``_min_interval`` (monotonic clock)."""
        async with self._lock:
            now = time.monotonic()
            wait = self._next_slot - now
            if wait > 0:
                await asyncio.sleep(wait)
                now = time.monotonic()
            self._next_slot = max(now, self._next_slot) + self._min_interval

    async def _human_pause(self, client: object, chat_id: int, text_len: int) -> None:
        if not self._s.SEND_TYPING_ACTION:
            return
        with suppress(Exception):
            await client.send_chat_action(chat_id, ChatAction.TYPING)  # type: ignore[attr-defined]
        delay = self._s.SEND_TYPING_BASE_DELAY + min(
            text_len / _CHARS_PER_SEC, self._s.SEND_TYPING_MAX_DELAY
        )
        delay += random.uniform(0, self._s.SEND_TYPING_JITTER)
        await asyncio.sleep(delay)

    async def _paused(self) -> bool:
        """Breaker state, cached for a few seconds and bounded so a dead Redis
        never stalls the send hot path (the cooldown is 30 min — 5 s lag is fine)."""
        now = time.monotonic()
        if now - self._pause_checked_at < self._pause_cache_ttl:
            return self._pause_state
        try:
            self._pause_state = bool(
                await asyncio.wait_for(get_redis().exists(Keys.SEND_PAUSE), timeout=1.0)
            )
        except Exception:
            self._pause_state = False  # degrade open: keep sending if Redis is unreachable
        self._pause_checked_at = now
        return self._pause_state

    async def _trip(self) -> None:
        """Open the circuit breaker for the cooldown window and alert admins once."""
        # Update the local cache first so THIS process stops sending immediately.
        self._pause_state = True
        self._pause_checked_at = time.monotonic()
        try:
            await get_redis().set(Keys.SEND_PAUSE, "peerflood", ex=self._s.SEND_PAUSE_SECONDS)
        except Exception as ex:  # noqa: BLE001
            logger.error(f"[send_guard] failed to set pause flag: {ex}")
        # Best-effort alert that bypasses throttle + pause so the operator is warned.
        if self._client is not None and self._admin_group_id is not None:
            mins = self._s.SEND_PAUSE_SECONDS // 60
            with suppress(Exception):
                await self._client.send_message(  # type: ignore[attr-defined]
                    chat_id=self._admin_group_id,
                    text=f"⚠️ PeerFlood detected — outbound sending paused for {mins} min.",
                )
