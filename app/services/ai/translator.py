"""LLM-backed translator that fills a KB row's four language variants.

When an admin teaches an answer in one language, the learning flow uses this to
translate the question + answer into all supported languages (uz / uz_cyr / ru /
en), so the same question asked in any language can match the row later.

Providers mirror the context resolver (Gemini REST / Ollama / OpenAI-compatible).
Everything degrades open: on any error, or when disabled / missing an API key, the
NullTranslator (or the base's error path) returns only the original language, which
reproduces the pre-translation behavior.
"""
from __future__ import annotations

import json
import re

import httpx

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.logging import logger
from app.services.ai.context_resolver import _extract_text as _extract_gemini_text
from app.services.ai.interfaces.i_translator import ITranslator
from app.services.ai.language import Language

_KEY_TO_LANG = {
    "uz": Language.UZBEK_LATIN,
    "uz_cyr": Language.UZBEK_CYRILLIC,
    "ru": Language.RUSSIAN,
    "en": Language.ENGLISH,
}
_LANG_TO_KEY = {v: k for k, v in _KEY_TO_LANG.items()}

_SYSTEM = (
    "You are a professional translator for a cargo company's support bot. "
    "Translate the user's text into all four variants and reply with ONLY a compact "
    'JSON object using EXACTLY these keys: "uz" (Uzbek, Latin script), '
    '"uz_cyr" (Uzbek, Cyrillic script), "ru" (Russian), "en" (English). '
    "Keep each translation natural, faithful, and concise. "
    "No explanations, no markdown, no code fences."
)

_MAX_TOKENS = 2048


def _redact(msg: str) -> str:
    """Strip API keys (e.g. ?key=... in Gemini URLs) from anything we log."""
    return re.sub(r"(key=)[^&\s'\"]+", r"\1***", msg)


def _user_block(text: str, source: Language) -> str:
    return f'Source language: {_LANG_TO_KEY.get(source, "uz")}\nText:\n"""{text}"""'


def _parse(raw: str, source: Language, original: str) -> dict[Language, str]:
    """Parse the model's JSON into {Language: text}; always keep the source original."""
    out: dict[Language, str] = {source: original}
    s = (raw or "").strip()
    if not s:
        return out
    # Strip accidental code fences, then grab the first {...} block.
    if s.startswith("```"):
        s = re.sub(r"^```[a-zA-Z]*\n?", "", s).strip().rstrip("`").strip()
    m = re.search(r"\{.*\}", s, re.DOTALL)
    if m:
        s = m.group(0)
    try:
        data = json.loads(s)
    except Exception:
        return out
    if not isinstance(data, dict):
        return out
    for key, lang in _KEY_TO_LANG.items():
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            out[lang] = value.strip()
    out[source] = original  # never overwrite the source with a round-tripped value
    return out


class _LLMTranslator(ITranslator):
    """Shared translate_all — subclasses only implement the raw chat call."""

    async def _chat(self, system: str, user: str) -> str:  # pragma: no cover - abstract
        raise NotImplementedError

    async def translate_all(self, *, text: str, source: Language) -> dict[Language, str]:
        original = (text or "").strip()
        if not original:
            return {source: original}
        try:
            raw = await self._chat(_SYSTEM, _user_block(original, source))
        except Exception as e:  # noqa: BLE001 - translation never blocks learning
            logger.warning(f"translation failed ({type(self).__name__}): {_redact(str(e))}")
            return {source: original}
        result = _parse(raw, source, original)
        logger.info(
            f"translated 1 text into {len(result)} language(s) via {type(self).__name__}"
        )
        return result


class GeminiTranslator(_LLMTranslator):
    BASE = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self) -> None:
        self._model = get_settings().GEMINI_CHAT_MODEL

    def _api_key(self) -> str:
        key = get_settings().GEMINI_API_KEY
        if not key:
            raise AppException("GEMINI_API_KEY not configured")
        return key

    async def _chat(self, system: str, user: str) -> str:
        url = f"{self.BASE}/{self._model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": 0.0,
                "maxOutputTokens": _MAX_TOKENS,
                "responseMimeType": "application/json",
            },
        }
        async with httpx.AsyncClient(timeout=30.0) as cli:
            resp = await cli.post(url, params={"key": self._api_key()}, json=payload)
            resp.raise_for_status()
            return _extract_gemini_text(resp.json())


class OllamaTranslator(_LLMTranslator):
    def __init__(self) -> None:
        s = get_settings()
        self._base = s.OLLAMA_BASE_URL.rstrip("/")
        self._model = s.OLLAMA_CHAT_MODEL

    async def _chat(self, system: str, user: str) -> str:
        url = f"{self._base}/api/chat"
        payload = {
            "model": self._model,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.0, "num_predict": _MAX_TOKENS},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        # Cold model load on first call can be slow.
        async with httpx.AsyncClient(timeout=120.0) as cli:
            resp = await cli.post(url, json=payload)
            resp.raise_for_status()
            return ((resp.json().get("message") or {}).get("content") or "")


class OpenAITranslator(_LLMTranslator):
    def __init__(self) -> None:
        s = get_settings()
        self._base_url = s.OPENAI_BASE_URL or None
        self._model = "gpt-4o-mini"
        self._client = None

    def _ensure_client(self):
        if self._client is None:
            from openai import AsyncOpenAI

            key = get_settings().OPENAI_API_KEY
            if not key:
                raise AppException("OPENAI_API_KEY not configured")
            kwargs: dict = {"api_key": key}
            if self._base_url:
                kwargs["base_url"] = self._base_url
            self._client = AsyncOpenAI(**kwargs)
        return self._client

    async def _chat(self, system: str, user: str) -> str:
        client = self._ensure_client()
        resp = await client.chat.completions.create(
            model=self._model,
            temperature=0.0,
            max_tokens=_MAX_TOKENS,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return resp.choices[0].message.content or ""


class NullTranslator(ITranslator):
    """No-op — stores only the original language. Used when translation is off."""

    async def translate_all(self, *, text: str, source: Language) -> dict[Language, str]:
        return {source: (text or "").strip()}


def build_translator() -> ITranslator:
    s = get_settings()
    if not s.TRANSLATION_ENABLED:
        return NullTranslator()

    provider = s.TRANSLATION_PROVIDER
    if provider == "gemini":
        if not s.GEMINI_API_KEY:
            logger.warning(
                "TRANSLATION_PROVIDER=gemini but no GEMINI_API_KEY — translations disabled"
            )
            return NullTranslator()
        return GeminiTranslator()
    if provider == "ollama":
        return OllamaTranslator()
    if provider == "openai":
        if not s.OPENAI_API_KEY:
            logger.warning(
                "TRANSLATION_PROVIDER=openai but no OPENAI_API_KEY — translations disabled"
            )
            return NullTranslator()
        return OpenAITranslator()

    logger.warning(f"Unknown TRANSLATION_PROVIDER={provider!r} — translations disabled")
    return NullTranslator()
