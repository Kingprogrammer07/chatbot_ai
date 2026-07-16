"""Celery task helpers."""
from __future__ import annotations

import asyncio
from collections.abc import Coroutine
from typing import Any, TypeVar

T = TypeVar("T")


def run_task(coro: Coroutine[Any, Any, T]) -> T:
    """Run a coroutine in a fresh event loop and dispose the DB engine afterward.

    Each Celery invocation calls asyncio.run(), which creates and closes a new
    event loop. asyncpg connections are bound to the loop that created them, so a
    pooled connection from a previous run would be attached to a dead loop and
    fail. Disposing the engine's pool after each run guarantees the next task
    starts with fresh connections on its own loop.
    """

    async def _runner() -> T:
        from app.core.database import engine

        try:
            return await coro
        finally:
            await engine.dispose()

    return asyncio.run(_runner())
