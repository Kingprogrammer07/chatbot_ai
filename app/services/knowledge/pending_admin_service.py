"""Admin-panel pending-question service. Answer via API → KB write + mark answered."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.core.database import db_session
from app.core.logging import logger
from app.repositories.knowledge_repository import KnowledgeRepository
from app.repositories.pending_repository import PendingRepository
from app.services.ai.interfaces.i_embedding_service import IEmbeddingService
from app.services.ai.language import Language
from app.services.knowledge.learning_service import _kb_payload_from_pending


class PendingAdminService:
    def __init__(self, embedding_service: IEmbeddingService) -> None:
        self.embedding_service = embedding_service

    async def list(
        self,
        *,
        status: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict[str, Any]], int]:
        async with db_session() as session:
            return await PendingRepository(session).list(
                status=status, offset=offset, limit=limit
            )

    async def get(self, pending_id: UUID) -> dict[str, Any] | None:
        async with db_session() as session:
            return await PendingRepository(session).get(pending_id)

    async def cancel(self, pending_id: UUID) -> bool:
        from sqlalchemy import update

        from app.db.models.pending_question import PendingQuestion

        async with db_session() as session:
            row = await PendingRepository(session).get(pending_id)
            if row is None:
                return False
            result = await session.execute(
                update(PendingQuestion)
                .where(PendingQuestion.id == pending_id)
                .values(
                    status="cancelled",
                    answered_at=datetime.now(timezone.utc),
                )
            )
            await session.flush()
            return bool(result.rowcount)

    async def answer(
        self,
        pending_id: UUID,
        *,
        answer: str,
        answered_by: str,
    ) -> UUID | None:
        if not answer.strip():
            return None
        async with db_session() as session:
            pending = await PendingRepository(session).get(pending_id)
            if pending is None or pending.get("status") != "waiting":
                return None

        try:
            embedding = await self.embedding_service.embed(pending["original_message"])
        except Exception as e:
            logger.error(f"Pending answer embed failed: {e}")
            return None

        kb_data = _kb_payload_from_pending(
            pending=pending,
            answer=answer.strip(),
            embedding=embedding,
            admin_username=answered_by,
        )

        async with db_session() as session:
            knowledge = await KnowledgeRepository(session).create(kb_data)
            knowledge_id: UUID = knowledge["id"]
            await PendingRepository(session).mark_answered(
                pending_id=pending_id,
                answer=answer.strip(),
                answered_by=answered_by,
                knowledge_id=knowledge_id,
            )
        return knowledge_id


__all__ = ["PendingAdminService", "Language"]
