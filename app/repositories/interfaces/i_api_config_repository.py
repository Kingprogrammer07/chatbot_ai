from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID


class IApiConfigRepository(ABC):
    @abstractmethod
    async def create(self, data: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    async def get(
        self, config_id: UUID, *, include_secret: bool = False
    ) -> dict[str, Any] | None: ...

    @abstractmethod
    async def update(
        self, config_id: UUID, data: dict[str, Any]
    ) -> dict[str, Any] | None: ...

    @abstractmethod
    async def deactivate(self, config_id: UUID) -> bool: ...

    @abstractmethod
    async def list_active(self) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def list(
        self, *, offset: int = 0, limit: int = 50
    ) -> tuple[list[dict[str, Any]], int]: ...
