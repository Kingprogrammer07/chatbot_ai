"""Postgres + pgvector implementation of IKnowledgeRepository."""
from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import desc, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models.knowledge import KnowledgeBase
from app.repositories.interfaces.i_knowledge_repository import IKnowledgeRepository


def _to_dict(row: KnowledgeBase) -> dict[str, Any]:
    return {
        "id": row.id,
        "question_original": row.question_original,
        "question_uz": row.question_uz,
        "question_uz_cyr": row.question_uz_cyr,
        "question_ru": row.question_ru,
        "question_en": row.question_en,
        "answer_uz": row.answer_uz,
        "answer_uz_cyr": row.answer_uz_cyr,
        "answer_ru": row.answer_ru,
        "answer_en": row.answer_en,
        "category_id": row.category_id,
        "source": row.source,
        "confidence_score": row.confidence_score,
        "use_count": row.use_count,
        "is_active": row.is_active,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
        "created_by": row.created_by,
        "updated_by": row.updated_by,
    }


class KnowledgeRepository(IKnowledgeRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def find_similar(
        self, embedding: list[float], threshold: float, limit: int = 5
    ) -> list[dict[str, Any]]:
        # Raise the HNSW candidate list (scoped to this transaction) so recall
        # doesn't silently degrade as the KB grows. ef is an int from config,
        # inlined because SET does not accept bind parameters.
        ef = int(get_settings().SIMILARITY_EF_SEARCH)
        await self.session.execute(text(f"SET LOCAL hnsw.ef_search = {ef}"))
        # Cosine distance via <=>; similarity = 1 - distance.
        distance = KnowledgeBase.question_embedding.cosine_distance(embedding)
        stmt = (
            select(KnowledgeBase, distance.label("distance"))
            .where(KnowledgeBase.is_active.is_(True))
            .where(KnowledgeBase.question_embedding.isnot(None))
            .order_by(distance)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        hits: list[dict[str, Any]] = []
        for row, dist in result.all():
            similarity = 1.0 - float(dist)
            if similarity >= threshold:
                payload = _to_dict(row)
                payload["similarity"] = similarity
                hits.append(payload)
        return hits

    async def get(self, knowledge_id: UUID) -> dict[str, Any] | None:
        result = await self.session.execute(
            select(KnowledgeBase).where(KnowledgeBase.id == knowledge_id)
        )
        row = result.scalar_one_or_none()
        return _to_dict(row) if row else None

    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        row = KnowledgeBase(**data)
        self.session.add(row)
        await self.session.flush()
        await self.session.refresh(row)
        return _to_dict(row)

    async def update(self, knowledge_id: UUID, data: dict[str, Any]) -> dict[str, Any] | None:
        if not data:
            return await self.get(knowledge_id)
        await self.session.execute(
            update(KnowledgeBase).where(KnowledgeBase.id == knowledge_id).values(**data)
        )
        await self.session.flush()
        return await self.get(knowledge_id)

    async def delete(self, knowledge_id: UUID) -> bool:
        # Soft delete only.
        result = await self.session.execute(
            update(KnowledgeBase)
            .where(KnowledgeBase.id == knowledge_id)
            .values(is_active=False)
        )
        await self.session.flush()
        return bool(result.rowcount)

    async def increment_use_count(self, knowledge_id: UUID) -> None:
        await self.session.execute(
            update(KnowledgeBase)
            .where(KnowledgeBase.id == knowledge_id)
            .values(use_count=KnowledgeBase.use_count + 1)
        )
        await self.session.flush()

    async def list(
        self,
        *,
        offset: int = 0,
        limit: int = 50,
        search: str | None = None,
        is_active: bool | None = True,
    ) -> tuple[list[dict[str, Any]], int]:
        stmt = select(KnowledgeBase)
        count_stmt = select(func.count(KnowledgeBase.id))
        if is_active is not None:
            stmt = stmt.where(KnowledgeBase.is_active.is_(is_active))
            count_stmt = count_stmt.where(KnowledgeBase.is_active.is_(is_active))
        if search:
            like = f"%{search}%"
            search_filter = or_(
                KnowledgeBase.question_original.ilike(like),
                KnowledgeBase.question_uz.ilike(like),
                KnowledgeBase.question_uz_cyr.ilike(like),
                KnowledgeBase.question_ru.ilike(like),
                KnowledgeBase.question_en.ilike(like),
            )
            stmt = stmt.where(search_filter)
            count_stmt = count_stmt.where(search_filter)
        stmt = stmt.order_by(desc(KnowledgeBase.updated_at)).offset(offset).limit(limit)

        rows = (await self.session.execute(stmt)).scalars().all()
        total = (await self.session.execute(count_stmt)).scalar_one()
        return [_to_dict(r) for r in rows], int(total)
