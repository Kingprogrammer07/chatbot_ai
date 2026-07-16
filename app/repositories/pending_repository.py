from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.pending_question import PendingQuestion
from app.repositories.interfaces.i_pending_repository import IPendingRepository


def _to_dict(row: PendingQuestion) -> dict[str, Any]:
    return {
        "id": row.id,
        "original_user_id": row.original_user_id,
        "original_username": row.original_username,
        "original_message": row.original_message,
        "original_language": row.original_language,
        "admin_group_id": row.admin_group_id,
        "admin_message_id": row.admin_message_id,
        "admin_answer": row.admin_answer,
        "answered_by": row.answered_by,
        "answered_at": row.answered_at,
        "status": row.status,
        "knowledge_id": row.knowledge_id,
        "created_at": row.created_at,
        "expires_at": row.expires_at,
    }


class PendingRepository(IPendingRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        row = PendingQuestion(**data)
        self.session.add(row)
        await self.session.flush()
        await self.session.refresh(row)
        return _to_dict(row)

    async def get(self, pending_id: UUID) -> dict[str, Any] | None:
        result = await self.session.execute(
            select(PendingQuestion).where(PendingQuestion.id == pending_id)
        )
        row = result.scalar_one_or_none()
        return _to_dict(row) if row else None

    async def get_by_admin_message(self, admin_message_id: int) -> dict[str, Any] | None:
        result = await self.session.execute(
            select(PendingQuestion)
            .where(PendingQuestion.admin_message_id == admin_message_id)
            .where(PendingQuestion.status == "waiting")
            .order_by(desc(PendingQuestion.created_at))
            .limit(1)
        )
        row = result.scalar_one_or_none()
        return _to_dict(row) if row else None

    async def mark_answered(
        self,
        pending_id: UUID,
        answer: str,
        answered_by: str,
        knowledge_id: UUID,
    ) -> None:
        await self.session.execute(
            update(PendingQuestion)
            .where(PendingQuestion.id == pending_id)
            .values(
                status="answered",
                admin_answer=answer,
                answered_by=answered_by,
                answered_at=datetime.now(UTC),
                knowledge_id=knowledge_id,
            )
        )
        await self.session.flush()

    async def mark_cancelled(self, pending_id: UUID) -> bool:
        result = await self.session.execute(
            update(PendingQuestion)
            .where(PendingQuestion.id == pending_id)
            .values(status="cancelled", answered_at=datetime.now(UTC))
        )
        await self.session.flush()
        return bool(result.rowcount)

    async def list(
        self,
        *,
        status: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict[str, Any]], int]:
        stmt = select(PendingQuestion)
        count_stmt = select(func.count(PendingQuestion.id))
        if status:
            stmt = stmt.where(PendingQuestion.status == status)
            count_stmt = count_stmt.where(PendingQuestion.status == status)
        stmt = stmt.order_by(desc(PendingQuestion.created_at)).offset(offset).limit(limit)
        rows = (await self.session.execute(stmt)).scalars().all()
        total = (await self.session.execute(count_stmt)).scalar_one()
        return [_to_dict(r) for r in rows], int(total)

    async def cleanup_expired(self) -> int:
        now = datetime.now(UTC)
        # Mark waiting rows whose expires_at has passed.
        result = await self.session.execute(
            update(PendingQuestion)
            .where(PendingQuestion.status == "waiting")
            .where(PendingQuestion.expires_at < now)
            .values(status="expired")
        )
        await self.session.flush()
        return int(result.rowcount or 0)
