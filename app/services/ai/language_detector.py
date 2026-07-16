"""Detect uz / uz_cyr / ru / en. Single responsibility — no DB, no replies."""
from __future__ import annotations

import re

from app.services.ai.interfaces.i_language_detector import ILanguageDetector
from app.services.ai.language import Language

# Letters that exist in Uzbek-Cyrillic but not in standard Russian (or are very rare).
UZBEK_CYRILLIC_MARKERS = set("ЎўҚқҒғҲҳ")

# Strong Uzbek-Latin markers: apostrophe forms (o'/g') are rare in English, so
# they reliably signal Uzbek. The bare digraphs "sh"/"ch" are weak — they also
# occur in common English words ("much", "wish") — so they are only consulted
# after dictionary-word matching fails to decide.
UZBEK_LATIN_STRONG_MARKERS = ["o'", "g'", "o`", "g`", "o‘", "g‘"]
UZBEK_LATIN_DIGRAPHS = ["sh", "ch"]

UZBEK_LATIN_WORDS = {
    "salom", "rahmat", "qanday", "narx", "yetkazib", "qanaqa",
    "kerak", "savol", "javob", "bormi", "yo'q", "ha",
}
RUSSIAN_WORDS = {
    "привет", "здравствуйте", "спасибо", "пожалуйста", "сколько",
    "цена", "доставка", "вопрос", "ответ", "да", "нет",
}
# Uzbek-Cyrillic words WITHOUT the special marker letters (ЎўҚқ…), which the
# marker fast-path already catches. Used to tell uz_cyr from Russian.
UZBEK_CYRILLIC_WORDS = {
    "салом", "рахмат", "раҳмат", "нарх", "керак", "савол", "жавоб",
    "ёрдам", "юк", "неча", "қанча", "қанақа", "борми", "йўқ", "ҳа",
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

        # Fast path: strong Uzbek-Latin markers (apostrophe forms rare in English)
        if any(marker in lower for marker in UZBEK_LATIN_STRONG_MARKERS):
            return Language.UZBEK_LATIN

        if cyr_count > lat_count and cyr_count > 0:
            # Cyrillic dominant. Uzbek-Cyrillic with a marker letter is already
            # caught above; here we disambiguate by an Uzbek-Cyrillic word set
            # before defaulting to Russian.
            if words & UZBEK_CYRILLIC_WORDS:
                return Language.UZBEK_CYRILLIC
            return Language.RUSSIAN

        if lat_count > 0:
            # Latin script — disambiguate by dictionary words FIRST, because the
            # bare sh/ch digraphs also occur in common English words.
            if words & UZBEK_LATIN_WORDS:
                return Language.UZBEK_LATIN
            if words & ENGLISH_WORDS:
                return Language.ENGLISH
            # Weak digraph heuristic only when dictionary words didn't decide.
            if any(d in lower for d in UZBEK_LATIN_DIGRAPHS):
                return Language.UZBEK_LATIN
            # Default Latin → Uzbek (primary user base)
            return Language.UZBEK_LATIN

        # No Latin and no dominant Cyrillic script detected.
        return Language.UNKNOWN
