"""build_multilingual_kb_payload — fills all language columns via the translator."""
from __future__ import annotations

from app.services.ai.language import Language
from app.services.ai.translator import NullTranslator, _parse, _redact
from app.services.knowledge.learning_service import build_multilingual_kb_payload


def test_redact_hides_api_key():
    msg = "429 for url 'https://x/v1beta/models/m:generateContent?key=AIzaSyABC123secret'"
    red = _redact(msg)
    assert "AIzaSyABC123secret" not in red
    assert "key=***" in red


def test_parse_extracts_json_even_with_code_fences():
    raw = '```json\n{"uz":"salom","uz_cyr":"салом","ru":"привет","en":"hi"}\n```'
    out = _parse(raw, Language.RUSSIAN, "ORIGINAL RU")
    assert out[Language.UZBEK_LATIN] == "salom"
    assert out[Language.UZBEK_CYRILLIC] == "салом"
    assert out[Language.ENGLISH] == "hi"
    # The source language keeps the original text, never the model's round-trip.
    assert out[Language.RUSSIAN] == "ORIGINAL RU"


def test_parse_bad_json_returns_source_only():
    out = _parse("sorry, I cannot do that", Language.UZBEK_LATIN, "orig")
    assert out == {Language.UZBEK_LATIN: "orig"}


class _FakeTranslator:
    """Returns all four languages; source maps back to the original text."""

    async def translate_all(self, *, text: str, source: Language) -> dict[Language, str]:
        return {
            Language.UZBEK_LATIN: f"{text} [uz]",
            Language.UZBEK_CYRILLIC: f"{text} [uz_cyr]",
            Language.RUSSIAN: f"{text} [ru]",
            Language.ENGLISH: f"{text} [en]",
            source: text,  # same key as source lang → overrides with the original
        }


class _FakeEmbedder:
    def __init__(self) -> None:
        self.embedded: str | None = None

    async def embed(self, text: str) -> list[float]:
        self.embedded = text
        return [0.1] * 1536


async def test_multilingual_payload_fills_all_languages():
    pending = {"original_message": "Yetkazib narxi qancha?", "original_language": "uz"}
    emb = _FakeEmbedder()
    payload = await build_multilingual_kb_payload(
        pending=pending,
        answer="1000 so'm",
        admin_username="admin",
        translator=_FakeTranslator(),
        embedding_service=emb,
    )
    assert payload is not None
    for col in (
        "question_uz", "question_uz_cyr", "question_ru", "question_en",
        "answer_uz", "answer_uz_cyr", "answer_ru", "answer_en",
    ):
        assert payload.get(col), f"{col} should be filled"
    # Source language keeps the original (not a round-tripped translation).
    assert payload["question_uz"] == "Yetkazib narxi qancha?"
    assert payload["answer_uz"] == "1000 so'm"
    # Embedding covers multiple language variants for cross-language recall.
    assert "[ru]" in emb.embedded and "[en]" in emb.embedded
    assert payload["source"] == "admin_taught"
    assert payload["question_original"] == "Yetkazib narxi qancha?"


async def test_null_translator_fills_only_source():
    pending = {"original_message": "How much?", "original_language": "en"}
    emb = _FakeEmbedder()
    payload = await build_multilingual_kb_payload(
        pending=pending,
        answer="1000",
        admin_username="admin",
        translator=NullTranslator(),
        embedding_service=emb,
    )
    assert payload is not None
    assert payload["question_en"] == "How much?"
    assert payload["answer_en"] == "1000"
    # Other languages remain unset (backward-compatible behavior).
    assert "question_ru" not in payload
    assert "answer_uz" not in payload
    # Embedding is just the single original variant.
    assert emb.embedded == "How much?"


async def test_embed_failure_returns_none():
    class _BadEmbedder:
        async def embed(self, text: str) -> list[float]:
            raise RuntimeError("boom")

    pending = {"original_message": "x", "original_language": "uz"}
    payload = await build_multilingual_kb_payload(
        pending=pending,
        answer="y",
        admin_username="a",
        translator=NullTranslator(),
        embedding_service=_BadEmbedder(),
    )
    assert payload is None


async def test_unknown_language_defaults_to_uzbek_latin():
    pending = {"original_message": "salom", "original_language": "fr"}
    emb = _FakeEmbedder()
    payload = await build_multilingual_kb_payload(
        pending=pending,
        answer="hi",
        admin_username="a",
        translator=NullTranslator(),
        embedding_service=emb,
    )
    assert payload is not None
    assert payload["question_uz"] == "salom"
    assert payload["answer_uz"] == "hi"
