from app.services.ai.language import Language
from app.services.ai.language_detector import LanguageDetector


def test_uzbek_cyrillic_marker_letters():
    d = LanguageDetector()
    assert d.detect("Қандай ёрдам кераk?") == Language.UZBEK_CYRILLIC


def test_uzbek_latin_apostrophe_markers():
    d = LanguageDetector()
    assert d.detect("Yetkazib berish narxi qancha?") == Language.UZBEK_LATIN
    assert d.detect("o'tkir qiziqaman") == Language.UZBEK_LATIN


def test_russian_dominant_cyrillic():
    d = LanguageDetector()
    assert d.detect("Сколько стоит доставка?") == Language.RUSSIAN


def test_uzbek_cyrillic_without_marker_letters():
    d = LanguageDetector()
    # No ЎўҚқ marker letters, but Uzbek-Cyrillic words → uz_cyr, not Russian.
    assert d.detect("Салом, ёрдам керак") == Language.UZBEK_CYRILLIC


def test_english_words():
    d = LanguageDetector()
    assert d.detect("How much is delivery?") == Language.ENGLISH


def test_unknown_for_empty():
    d = LanguageDetector()
    assert d.detect("") == Language.UNKNOWN
    assert d.detect("    ") == Language.UNKNOWN
