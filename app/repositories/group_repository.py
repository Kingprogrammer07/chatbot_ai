from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.linked_group import LinkedGroup
from app.repositories.interfaces.i_group_repository import IGroupRepository


def _to_dict(row: LinkedGroup) -> dict[str, Any]:
    return {
        "id": row.id,
        "group_id": row.group_id,
        "group_title": row.group_title,
        "group_username": row.group_username,
        "is_admin_group": row.is_admin_group,
        "learn_from_group": row.learn_from_group,
        "is_active": row.is_active,
        "added_at": row.added_at,
    }


class GroupRepository(IGroupRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        row = LinkedGroup(**data)
        self.session.add(row)
        await self.session.flush()
        await self.session.refresh(row)
        return _to_dict(row)

    async def get(self, group_pk: UUID) -> dict[str, Any] | None:
        row = (
            await self.session.execute(
                select(LinkedGroup).where(LinkedGroup.id == group_pk)
            )
        ).scalar_one_or_none()
        return _to_dict(row) if row else None

    async def get_by_telegram_id(self, group_id: int) -> dict[str, Any] | None:
        row = (
            await self.session.execute(
                select(LinkedGroup).where(LinkedGroup.group_id == group_id)
            )
        ).scalar_one_or_none()
        return _to_dict(row) if row else None

    async def update(self, group_pk: UUID, data: dict[str, Any]) -> dict[str, Any] | None:
        if not data:
            return await self.get(group_pk)
        await self.session.execute(
            update(LinkedGroup).where(LinkedGroup.id == group_pk).values(**data)
        )
        await self.session.flush()
        return await self.get(group_pk)

    async def deactivate(self, group_pk: UUID) -> bool:
        result = await self.session.execute(
            update(LinkedGroup).where(LinkedGroup.id == group_pk).values(is_active=False)
        )
        await self.session.flush()
        return bool(result.rowcount)

    async def list(
        self, *, offset: int = 0, limit: int = 50
    ) -> tuple[list[dict[str, Any]], int]:
        stmt = (
            select(LinkedGroup)
            .order_by(desc(LinkedGroup.added_at))
            .offset(offset)
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        total = (
            await self.session.execute(select(func.count(LinkedGroup.id)))
        ).scalar_one()
        return [_to_dict(r) for r in rows], int(total)
