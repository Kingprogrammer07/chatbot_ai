from __future__ import annotations

from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.conversation import Conversation
from app.repositories.interfaces.i_conversation_repository import IConversationRepository


def _to_dict(row: Conversation) -> dict[str, Any]:
    return {
        "id": row.id,
        "user_id": row.user_id,
        "telegram_user_id": row.telegram_user_id,
        "message_text": row.message_text,
        "direction": row.direction,
        "language": row.language,
        "knowledge_id": row.knowledge_id,
        "media_type": row.media_type,
        "intent": row.intent,
        "response_time_ms": row.response_time_ms,
        "created_at": row.created_at,
    }


class ConversationRepository(IConversationRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def log(self, data: dict[str, Any]) -> None:
        row = Conversation(**data)
        self.session.add(row)
        await self.session.flush()

    async def list_for_user(
        self, telegram_user_id: int, *, offset: int = 0, limit: int = 50
    ) -> tuple[list[dict[str, Any]], int]:
        stmt = (
            select(Conversation)
            .where(Conversation.telegram_user_id == telegram_user_id)
            .order_by(desc(Conversation.created_at))
            .offset(offset)
            .limit(limit)
        )
        count_stmt = select(func.count(Conversation.id)).where(
            Conversation.telegram_user_id == telegram_user_id
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        total = (await self.session.execute(count_stmt)).scalar_one()
        return [_to_dict(r) for r in rows], int(total)
