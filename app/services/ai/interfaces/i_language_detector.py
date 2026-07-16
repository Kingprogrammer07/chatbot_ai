from __future__ import annotations

from abc import ABC, abstractmethod

from app.services.ai.language import Language


class ILanguageDetector(ABC):
    @abstractmethod
    def detect(self, text: str) -> Language: ...
