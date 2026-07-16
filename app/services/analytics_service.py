"""Aggregate stats for /api/v1/analytics/* endpoints."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import desc, func, select

from app.core.database import db_session
from app.db.models.conversation import Conversation
from app.db.models.knowledge import KnowledgeBase
from app.db.models.pending_question import PendingQuestion
from app.db.models.user import TelegramUser


class AnalyticsService:
    async def overview(self) -> dict[str, Any]:
        async with db_session() as session:
            total_kb = (
                await session.execute(
                    select(func.count(KnowledgeBase.id)).where(
                        KnowledgeBase.is_active.is_(True)
                    )
                )
            ).scalar_one()
            total_users = (
                await session.execute(select(func.count(TelegramUser.id)))
            ).scalar_one()
            total_conversations = (
                await session.execute(select(func.count(Conversation.id)))
            ).scalar_one()
            pending_waiting = (
                await session.execute(
                    select(func.count(PendingQuestion.id)).where(
                        PendingQuestion.status == "waiting"
                    )
                )
            ).scalar_one()
            pending_answered = (
                await session.execute(
                    select(func.count(PendingQuestion.id)).where(
                        PendingQuestion.status == "answered"
                    )
                )
            ).scalar_one()

            # 24h activity
            since = datetime.now(timezone.utc) - timedelta(hours=24)
            messages_24h = (
                await session.execute(
                    select(func.count(Conversation.id)).where(
                        Conversation.created_at >= since
                    )
                )
            ).scalar_one()

            avg_response_ms = (
                await session.execute(
                    select(func.avg(Conversation.response_time_ms)).where(
                        Conversation.response_time_ms.isnot(None)
                    )
                )
            ).scalar()

        return {
            "knowledge_total": int(total_kb),
            "users_total": int(total_users),
            "conversations_total": int(total_conversations),
            "pending_waiting": int(pending_waiting),
            "pending_answered": int(pending_answered),
            "messages_last_24h": int(messages_24h),
            "avg_response_ms": float(avg_response_ms) if avg_response_ms else None,
        }

    async def top_questions(self, *, limit: int = 20) -> list[dict[str, Any]]:
        async with db_session() as session:
            rows = (
                await session.execute(
                    select(
                        KnowledgeBase.id,
                        KnowledgeBase.question_original,
                        KnowledgeBase.use_count,
                    )
                    .where(KnowledgeBase.is_active.is_(True))
                    .order_by(desc(KnowledgeBase.use_count))
                    .limit(limit)
                )
            ).all()
        return [
            {"id": r[0], "question": r[1], "use_count": int(r[2])} for r in rows
        ]

    async def unanswered(self, *, limit: int = 50) -> list[dict[str, Any]]:
        async with db_session() as session:
            rows = (
                await session.execute(
                    select(
                        PendingQuestion.id,
                        PendingQuestion.original_message,
                        PendingQuestion.original_language,
                        PendingQuestion.created_at,
                        PendingQuestion.status,
                    )
                    .where(PendingQuestion.status.in_(["waiting", "expired"]))
                    .order_by(desc(PendingQuestion.created_at))
                    .limit(limit)
                )
            ).all()
        return [
            {
                "id": r[0],
                "question": r[1],
                "language": r[2],
                "created_at": r[3],
                "status": r[4],
            }
            for r in rows
        ]
