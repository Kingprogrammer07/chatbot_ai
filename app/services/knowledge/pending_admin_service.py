"""Admin-panel pending-question service. Answer via API → KB write + mark answered."""
from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.database import db_session
from app.repositories.knowledge_repository import KnowledgeRepository
from app.repositories.pending_repository import PendingRepository
from app.services.ai.interfaces.i_embedding_service import IEmbeddingService
from app.services.ai.interfaces.i_translator import ITranslator
from app.services.ai.language import Language
from app.services.knowledge.learning_service import build_multilingual_kb_payload


class PendingAdminService:
    def __init__(
        self,
        embedding_service: IEmbeddingService,
        translator: ITranslator,
    ) -> None:
        self.embedding_service = embedding_service
        self.translator = translator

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
        async with db_session() as session:
            repo = PendingRepository(session)
            if await repo.get(pending_id) is None:
                return False
            return await repo.mark_cancelled(pending_id)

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

        kb_data = await build_multilingual_kb_payload(
            pending=pending,
            answer=answer.strip(),
            admin_username=answered_by,
            translator=self.translator,
            embedding_service=self.embedding_service,
        )
        if kb_data is None:
            return None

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
