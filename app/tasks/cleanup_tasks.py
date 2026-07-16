"""Celery cleanup tasks — runs on a beat schedule (hourly)."""
from __future__ import annotations

import asyncio

from app.core.celery_app import celery_app
from app.core.database import db_session
from app.core.logging import logger
from app.repositories.pending_repository import PendingRepository


async def _async_cleanup_expired_pending() -> int:
    async with db_session() as session:
        return await PendingRepository(session).cleanup_expired()


@celery_app.task(name="app.tasks.cleanup_tasks.cleanup_expired_pending")
def cleanup_expired_pending() -> int:
    try:
        count = asyncio.run(_async_cleanup_expired_pending())
        logger.info(f"cleanup_expired_pending: {count} rows expired")
        return int(count)
    except Exception as e:
        logger.error(f"cleanup_expired_pending failed: {e}")
        return 0
