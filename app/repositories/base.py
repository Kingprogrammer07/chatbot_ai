"""Generic base repository with common CRUD operations."""
from __future__ import annotations

from typing import Any, Generic, Type, TypeVar
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    model: Type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, id_: UUID) -> ModelT | None:
        result = await self.session.execute(select(self.model).where(self.model.id == id_))
        return result.scalar_one_or_none()

    async def list(self, *, offset: int = 0, limit: int = 50) -> list[ModelT]:
        result = await self.session.execute(
            select(self.model).offset(offset).limit(limit)
        )
        return list(result.scalars().all())

    async def add(self, instance: ModelT) -> ModelT:
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def update(self, id_: UUID, **fields: Any) -> ModelT | None:
        if not fields:
            return await self.get(id_)
        await self.session.execute(
            update(self.model).where(self.model.id == id_).values(**fields)
        )
        await self.session.flush()
        return await self.get(id_)

    async def delete(self, id_: UUID) -> bool:
        instance = await self.get(id_)
        if not instance:
            return False
        await self.session.delete(instance)
        await self.session.flush()
        return True
