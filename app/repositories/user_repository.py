from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import TelegramUser
from app.repositories.interfaces.i_user_repository import IUserRepository


def _to_dict(row: TelegramUser) -> dict[str, Any]:
    return {
        "id": row.id,
        "telegram_id": row.telegram_id,
        "username": row.username,
        "first_name": row.first_name,
        "last_name": row.last_name,
        "preferred_language": row.preferred_language,
        "is_introduced": row.is_introduced,
        "message_count": row.message_count,
        "last_seen": row.last_seen,
        "is_blocked": row.is_blocked,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


class UserRepository(IUserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_or_create(
        self,
        telegram_id: int,
        *,
        username: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
    ) -> dict[str, Any]:
        result = await self.session.execute(
            select(TelegramUser).where(TelegramUser.telegram_id == telegram_id)
        )
        row = result.scalar_one_or_none()
        if row is None:
            row = TelegramUser(
                telegram_id=telegram_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                message_count=1,  # this message counts as the first
                last_seen=datetime.now(UTC),
            )
            self.session.add(row)
            await self.session.flush()
            await self.session.refresh(row)  # populate server defaults (id, timestamps)
        else:
            # ORM attribute mutation → one UPDATE, no trailing refresh, and the
            # message-count bump folded in (was a second UPDATE + double last_seen).
            if username is not None:
                row.username = username
            if first_name is not None:
                row.first_name = first_name
            if last_name is not None:
                row.last_name = last_name
            row.last_seen = datetime.now(UTC)
            row.message_count = (row.message_count or 0) + 1
            await self.session.flush()
        return _to_dict(row)

    async def get_by_telegram_id(self, telegram_id: int) -> dict[str, Any] | None:
        result = await self.session.execute(
            select(TelegramUser).where(TelegramUser.telegram_id == telegram_id)
        )
        row = result.scalar_one_or_none()
        return _to_dict(row) if row else None

    async def get(self, user_id: UUID) -> dict[str, Any] | None:
        result = await self.session.execute(
            select(TelegramUser).where(TelegramUser.id == user_id)
        )
        row = result.scalar_one_or_none()
        return _to_dict(row) if row else None

    async def update_language(self, telegram_id: int, language: str) -> None:
        await self.session.execute(
            update(TelegramUser)
            .where(TelegramUser.telegram_id == telegram_id)
            .values(preferred_language=language)
        )
        await self.session.flush()

    async def mark_introduced(self, telegram_id: int) -> None:
        await self.session.execute(
            update(TelegramUser)
            .where(TelegramUser.telegram_id == telegram_id)
            .values(is_introduced=True)
        )
        await self.session.flush()

    async def set_blocked(self, telegram_id: int, is_blocked: bool) -> None:
        await self.session.execute(
            update(TelegramUser)
            .where(TelegramUser.telegram_id == telegram_id)
            .values(is_blocked=is_blocked)
        )
        await self.session.flush()

    async def increment_message_count(self, telegram_id: int) -> None:
        await self.session.execute(
            update(TelegramUser)
            .where(TelegramUser.telegram_id == telegram_id)
            .values(
                message_count=TelegramUser.message_count + 1,
                last_seen=datetime.now(UTC),
            )
        )
        await self.session.flush()

    async def list(
        self, *, offset: int = 0, limit: int = 50
    ) -> tuple[list[dict[str, Any]], int]:
        stmt = (
            select(TelegramUser)
            .order_by(desc(TelegramUser.last_seen))
            .offset(offset)
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        total = (
            await self.session.execute(select(func.count(TelegramUser.id)))
        ).scalar_one()
        return [_to_dict(r) for r in rows], int(total)
