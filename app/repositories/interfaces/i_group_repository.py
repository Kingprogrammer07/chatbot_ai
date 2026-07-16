from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID


class IGroupRepository(ABC):
    @abstractmethod
    async def create(self, data: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    async def get(self, group_pk: UUID) -> dict[str, Any] | None: ...

    @abstractmethod
    async def get_by_telegram_id(self, group_id: int) -> dict[str, Any] | None: ...

    @abstractmethod
    async def update(
        self, group_pk: UUID, data: dict[str, Any]
    ) -> dict[str, Any] | None: ...

    @abstractmethod
    async def deactivate(self, group_pk: UUID) -> bool: ...

    @abstractmethod
    async def list(
        self, *, offset: int = 0, limit: int = 50
    ) -> tuple[list[dict[str, Any]], int]: ...
