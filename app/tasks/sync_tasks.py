"""Passive group learning + bot status heartbeat. Phase 4 surface — placeholder logic."""
from __future__ import annotations

from datetime import UTC, datetime

from app.core.celery_app import celery_app
from app.core.logging import logger
from app.core.redis_client import Keys, get_redis
from app.tasks import run_task


async def _async_heartbeat() -> str:
    redis = get_redis()
    now_iso = datetime.now(UTC).isoformat()
    await redis.set(Keys.BOT_STATUS, now_iso, ex=120)
    return now_iso


@celery_app.task(name="app.tasks.sync_tasks.heartbeat")
def heartbeat() -> str:
    try:
        return run_task(_async_heartbeat())
    except Exception as e:
        logger.error(f"heartbeat failed: {e}")
        return ""


@celery_app.task(name="app.tasks.sync_tasks.sync_group_messages")
def sync_group_messages(group_id: int, limit: int = 100) -> int:
    """Stub for passive group learning. Real impl reads recent group history,
    matches admin Q&A pairs, and feeds them through LearningService.
    Logged so ops sees the call land."""
    logger.info(
        f"sync_group_messages stub called group_id={group_id} limit={limit}"
    )
    return 0
