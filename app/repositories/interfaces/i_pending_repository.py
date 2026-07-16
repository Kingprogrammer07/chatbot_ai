from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID


class IPendingRepository(ABC):
    @abstractmethod
    async def create(self, data: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    async def get(self, pending_id: UUID) -> dict[str, Any] | None: ...

    @abstractmethod
    async def get_by_admin_message(self, admin_message_id: int) -> dict[str, Any] | None: ...

    @abstractmethod
    async def mark_answered(
        self,
        pending_id: UUID,
        answer: str,
        answered_by: str,
        knowledge_id: UUID,
    ) -> None: ...

    @abstractmethod
    async def mark_cancelled(self, pending_id: UUID) -> bool: ...

    @abstractmethod
    async def list(
        self,
        *,
        status: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict[str, Any]], int]: ...

    @abstractmethod
    async def cleanup_expired(self) -> int: ...
