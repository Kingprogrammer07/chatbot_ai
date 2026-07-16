"""Interface: rewrite a user message into a self-contained query using prior turns."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.services.ai.language import Language


class IContextResolver(ABC):
    @abstractmethod
    async def resolve(
        self,
        *,
        message: str,
        history: list[dict[str, Any]],
        language: Language,
    ) -> str:
        """Returns rewritten query (or the original message if rewrite is unnecessary)."""
        ...
