from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID


class IUserRepository(ABC):
    @abstractmethod
    async def get_or_create(
        self,
        telegram_id: int,
        *,
        username: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
    ) -> dict[str, Any]: ...

    @abstractmethod
    async def get_by_telegram_id(self, telegram_id: int) -> dict[str, Any] | None: ...

    @abstractmethod
    async def get(self, user_id: UUID) -> dict[str, Any] | None: ...

    @abstractmethod
    async def update_language(self, telegram_id: int, language: str) -> None: ...

    @abstractmethod
    async def mark_introduced(self, telegram_id: int) -> None: ...

    @abstractmethod
    async def set_blocked(self, telegram_id: int, is_blocked: bool) -> None: ...

    @abstractmethod
    async def increment_message_count(self, telegram_id: int) -> None: ...

    @abstractmethod
    async def list(
        self, *, offset: int = 0, limit: int = 50
    ) -> tuple[list[dict[str, Any]], int]: ...
