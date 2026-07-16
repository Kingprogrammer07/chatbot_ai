"""Admin-panel knowledge service. Embeds on write, semantic search, soft-delete."""
from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.database import db_session
from app.core.logging import logger
from app.repositories.knowledge_repository import KnowledgeRepository
from app.services.ai.interfaces.i_embedding_service import IEmbeddingService


class KnowledgeAdminService:
    def __init__(self, embedding_service: IEmbeddingService) -> None:
        self.embedding_service = embedding_service

    async def create(self, data: dict[str, Any], *, created_by: str | None = None) -> dict[str, Any]:
        question = data.get("question_original") or ""
        if not question.strip():
            raise ValueError("question_original required")
        embedding = await self.embedding_service.embed(question)
        payload = {**data, "question_embedding": embedding}
        if created_by:
            payload["created_by"] = created_by
        async with db_session() as session:
            return await KnowledgeRepository(session).create(payload)

    async def update(
        self,
        knowledge_id: UUID,
        data: dict[str, Any],
        *,
        updated_by: str | None = None,
    ) -> dict[str, Any] | None:
        clean = {k: v for k, v in data.items() if v is not None}
        if "question_original" in clean and clean["question_original"]:
            try:
                clean["question_embedding"] = await self.embedding_service.embed(
                    clean["question_original"]
                )
            except Exception as e:
                logger.error(f"Re-embed failed on update {knowledge_id}: {e}")
                raise
        if updated_by:
            clean["updated_by"] = updated_by
        async with db_session() as session:
            return await KnowledgeRepository(session).update(knowledge_id, clean)

    async def get(self, knowledge_id: UUID) -> dict[str, Any] | None:
        async with db_session() as session:
            return await KnowledgeRepository(session).get(knowledge_id)

    async def list(
        self,
        *,
        offset: int = 0,
        limit: int = 50,
        search: str | None = None,
        is_active: bool | None = True,
    ) -> tuple[list[dict[str, Any]], int]:
        async with db_session() as session:
            return await KnowledgeRepository(session).list(
                offset=offset, limit=limit, search=search, is_active=is_active
            )

    async def delete(self, knowledge_id: UUID) -> bool:
        async with db_session() as session:
            return await KnowledgeRepository(session).delete(knowledge_id)

    async def search(
        self, *, query: str, threshold: float = 0.82, limit: int = 5
    ) -> list[dict[str, Any]]:
        embedding = await self.embedding_service.embed(query)
        async with db_session() as session:
            return await KnowledgeRepository(session).find_similar(
                embedding=embedding, threshold=threshold, limit=limit
            )

    async def bulk_create(
        self, items: list[dict[str, Any]], *, created_by: str | None = None
    ) -> dict[str, int]:
        inserted = 0
        skipped = 0
        for item in items:
            try:
                await self.create(item, created_by=created_by)
                inserted += 1
            except Exception as e:
                logger.warning(f"bulk_create skipped: {e}")
                skipped += 1
        return {"inserted": inserted, "skipped": skipped, "total": len(items)}
