"""Interface: translate a text into all supported languages for KB storage."""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.services.ai.language import Language


class ITranslator(ABC):
    @abstractmethod
    async def translate_all(self, *, text: str, source: Language) -> dict[Language, str]:
        """Translate ``text`` into every supported language.

        Returns a mapping ``{Language: text}``. The ``source`` language always maps
        to the original (never round-tripped). Other languages are included only
        when translation succeeds — callers must tolerate missing keys. On any
        failure the implementation returns just ``{source: text}`` (degrade open).
        """
        ...
