from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID


class IKnowledgeRepository(ABC):
    @abstractmethod
    async def find_similar(
        self, embedding: list[float], threshold: float, limit: int = 5
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def get(self, knowledge_id: UUID) -> dict[str, Any] | None: ...

    @abstractmethod
    async def create(self, data: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    async def update(self, knowledge_id: UUID, data: dict[str, Any]) -> dict[str, Any] | None: ...

    @abstractmethod
    async def delete(self, knowledge_id: UUID) -> bool: ...

    @abstractmethod
    async def increment_use_count(self, knowledge_id: UUID) -> None: ...

    @abstractmethod
    async def list(
        self,
        *,
        offset: int = 0,
        limit: int = 50,
        search: str | None = None,
        is_active: bool | None = True,
    ) -> tuple[list[dict[str, Any]], int]: ...
