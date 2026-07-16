from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class IConversationRepository(ABC):
    @abstractmethod
    async def log(self, data: dict[str, Any]) -> None: ...

    @abstractmethod
    async def list_for_user(
        self, telegram_user_id: int, *, offset: int = 0, limit: int = 50
    ) -> tuple[list[dict[str, Any]], int]: ...
