"""Detect uz / uz_cyr / ru / en. Single responsibility — no DB, no replies."""
from __future__ import annotations

import re

from app.services.ai.interfaces.i_language_detector import ILanguageDetector
from app.services.ai.language import Language

# Letters that exist in Uzbek-Cyrillic but not in standard Russian (or are very rare).
UZBEK_CYRILLIC_MARKERS = set("ЎўҚқҒғҲҳ")

# Latin Uzbek markers (digraphs / apostrophes typical of o'/g').
UZBEK_LATIN_MARKERS = ["sh", "ch", "o'", "g'", "o`", "g`", "o‘", "g‘"]

UZBEK_LATIN_WORDS = {
    "salom", "rahmat", "qanday", "narx", "yetkazib", "qanaqa",
    "kerak", "savol", "javob", "bormi", "yo'q", "ha",
}
RUSSIAN_WORDS = {
    "привет", "здравствуйте", "спасибо", "пожалуйста", "сколько",
    "цена", "доставка", "вопрос", "ответ", "да", "нет",
}
ENGLISH_WORDS = {
    "hello", "hi", "thanks", "thank", "price", "delivery",
    "question", "answer", "yes", "no", "how", "what",
}

CYRILLIC_RE = re.compile(r"[Ѐ-ӿ]")
LATIN_RE = re.compile(r"[A-Za-z]")


class LanguageDetector(ILanguageDetector):
    """Heuristic detector. Cheap, deterministic, no external deps."""

    def detect(self, text: str) -> Language:
        if not text or not text.strip():
            return Language.UNKNOWN

        t = text.strip()
        lower = t.lower()
        words = set(re.findall(r"[\w']+", lower))

        cyr_count = len(CYRILLIC_RE.findall(t))
        lat_count = len(LATIN_RE.findall(t))

        # Fast path: explicit Uzbek-Cyrillic markers
        if any(ch in UZBEK_CYRILLIC_MARKERS for ch in t):
            return Language.UZBEK_CYRILLIC

        # Fast path: Uzbek-Latin markers/digraphs
        if any(marker in lower for marker in UZBEK_LATIN_MARKERS):
            return Language.UZBEK_LATIN

        if cyr_count > lat_count and cyr_count > 0:
            # Cyrillic dominant — Russian (Uzbek-cyr already caught above)
            if words & UZBEK_LATIN_WORDS:
                return Language.UZBEK_CYRILLIC
            return Language.RUSSIAN

        if lat_count > 0:
            # Latin script — disambiguate Uzbek vs English
            if words & UZBEK_LATIN_WORDS:
                return Language.UZBEK_LATIN
            if words & ENGLISH_WORDS:
                return Language.ENGLISH
            # Default Latin → Uzbek (primary user base)
            return Language.UZBEK_LATIN

        if cyr_count > 0:
            if words & RUSSIAN_WORDS:
                return Language.RUSSIAN
            return Language.RUSSIAN

        return Language.UNKNOWN
