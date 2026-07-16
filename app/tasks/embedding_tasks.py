"""Background embedding tasks — re-embed KB rows missing or stale embeddings."""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select, update

from app.core.celery_app import celery_app
from app.core.database import db_session
from app.core.logging import logger
from app.core.redis_client import get_redis
from app.db.models.knowledge import KnowledgeBase
from app.services.ai.embedding_service import build_embedding_service
from app.tasks import run_task


async def _async_embed_one(knowledge_id: UUID) -> bool:
    async with db_session() as session:
        row = (
            await session.execute(
                select(KnowledgeBase).where(KnowledgeBase.id == knowledge_id)
            )
        ).scalar_one_or_none()
        if row is None or not row.question_original:
            return False
    embedder = build_embedding_service()
    try:
        embedding = await embedder.embed(row.question_original)
    except Exception as e:
        logger.error(f"embed_knowledge {knowledge_id} failed: {e}")
        return False
    async with db_session() as session:
        await session.execute(
            update(KnowledgeBase)
            .where(KnowledgeBase.id == knowledge_id)
            .values(question_embedding=embedding)
        )
        await session.flush()
    return True


@celery_app.task(name="app.tasks.embedding_tasks.embed_knowledge")
def embed_knowledge(knowledge_id: str) -> bool:
    try:
        return bool(run_task(_async_embed_one(UUID(knowledge_id))))
    except Exception as e:
        logger.error(f"embed_knowledge entrypoint failed: {e}")
        return False


async def _async_backfill_missing(limit: int) -> int:
    # Advisory lock so an overlapping beat run + manual trigger don't both
    # re-embed (and re-bill) the same NULL-embedding rows.
    redis = get_redis()
    lock_key = "bot:lock:backfill_embeddings"
    try:
        got = await redis.set(lock_key, "1", nx=True, ex=600)
    except Exception:
        got = True  # Redis unavailable — proceed without the advisory lock
    if not got:
        logger.info("backfill_missing_embeddings: another run holds the lock — skipping")
        return 0
    try:
        async with db_session() as session:
            rows = (
                await session.execute(
                    select(KnowledgeBase.id)
                    .where(KnowledgeBase.question_embedding.is_(None))
                    .where(KnowledgeBase.is_active.is_(True))
                    .limit(limit)
                )
            ).all()
        ids = [r[0] for r in rows]
        done = 0
        for kid in ids:
            if await _async_embed_one(kid):
                done += 1
        return done
    finally:
        try:
            await redis.delete(lock_key)
        except Exception:
            pass


@celery_app.task(name="app.tasks.embedding_tasks.backfill_missing_embeddings")
def backfill_missing_embeddings(limit: int = 100) -> int:
    try:
        n = run_task(_async_backfill_missing(limit))
        logger.info(f"backfill_missing_embeddings: {n} embedded")
        return n
    except Exception as e:
        logger.error(f"backfill_missing_embeddings failed: {e}")
        return 0
