"""Language enum + helpers — separate file to avoid circular imports."""
from __future__ import annotations

from enum import Enum


class Language(str, Enum):
    UZBEK_LATIN = "uz"
    UZBEK_CYRILLIC = "uz_cyr"
    RUSSIAN = "ru"
    ENGLISH = "en"
    UNKNOWN = "unknown"


SUPPORTED = {Language.UZBEK_LATIN, Language.UZBEK_CYRILLIC, Language.RUSSIAN, Language.ENGLISH}


def kb_question_field(lang: Language) -> str | None:
    return {
        Language.UZBEK_LATIN: "question_uz",
        Language.UZBEK_CYRILLIC: "question_uz_cyr",
        Language.RUSSIAN: "question_ru",
        Language.ENGLISH: "question_en",
    }.get(lang)


def kb_answer_field(lang: Language) -> str | None:
    return {
        Language.UZBEK_LATIN: "answer_uz",
        Language.UZBEK_CYRILLIC: "answer_uz_cyr",
        Language.RUSSIAN: "answer_ru",
        Language.ENGLISH: "answer_en",
    }.get(lang)
