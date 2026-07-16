"""Conversation-context query rewriter.

Goal: convert a short / pronoun-laden follow-up like "10 kg" or "a Toshkentga-chi?"
into a self-contained query like "Yukni 10 kg vaznida yetkazib berish narxi qancha?"
so the embedding similarity search has enough surface to match a KB row.

Two-stage pipeline:
1. Heuristic gate (`needs_rewrite`) — skips the LLM call when the message is
   clearly standalone (long, has subject + verb, etc.). Cheap.
2. Gemini chat — rewrites using the last N turns. Returns the rewritten string.

If the LLM call fails, falls back to the original message — never blocks the
brain pipeline.
"""
from __future__ import annotations

import re
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.logging import logger
from app.services.ai.interfaces.i_context_resolver import IContextResolver
from app.services.ai.language import Language


def _redact(msg: str) -> str:
    """Strip API keys (e.g. ?key=... in Gemini URLs) from anything we log."""
    return re.sub(r"(key=)[^&\s'\"]+", r"\1***", msg)


# Words / patterns that strongly hint at a follow-up that needs prior context.
_FOLLOWUP_HINTS = {
    # Uzbek
    "u", "shu", "uniki", "shuniki", "esa", "ham", "buni", "shuni",
    "ha", "yo'q", "yo‘q", "yoq", "xo'p", "xop", "mayli",
    # Russian
    "а", "это", "то", "эта", "тот", "та", "да", "нет",
    # English
    "it", "that", "this", "yes", "no", "ok",
}

# Standalone messages typically have these markers (price/track/question words).
_STANDALONE_HINTS = re.compile(
    r"\b(narx|price|cost|стоимость|цена|track|kuzat|отслеж|how|qanday|как|"
    r"qancha|сколько|nima|что|when|ne)\b",
    re.IGNORECASE,
)

_PROMPTS: dict[Language, str] = {
    Language.UZBEK_LATIN: (
        "Sen — operator yordamchisi. Foydalanuvchining oxirgi xabarini, "
        "avvalgi suhbat asosida, mustaqil va to'liq SAVOLga aylantir. "
        "Faqat yangi savolni qaytaring, hech qanday izoh qo'shmang. "
        "Agar avvalgi kontekst ortiqcha bo'lsa, foydalanuvchining xabarini "
        "o'zgarishsiz qaytaring."
    ),
    Language.UZBEK_CYRILLIC: (
        "Сен — оператор ёрдамчиси. Фойдаланувчининг охирги хабарини, "
        "аввалги суҳбат асосида, мустақил ва тўлиқ САВОЛга айлантир. "
        "Фақат янги саволни қайтаринг, ҳеч қандай изоҳ қўшманг. "
        "Агар аввалги контекст ортиқча бўлса, фойдаланувчининг хабарини "
        "ўзгартиришсиз қайтаринг."
    ),
    Language.RUSSIAN: (
        "Ты — помощник оператора. Перепиши последнее сообщение пользователя "
        "в самостоятельный, полный ВОПРОС с учётом предыдущей беседы. "
        "Верни только переписанный вопрос, без пояснений. "
        "Если контекст не нужен, верни сообщение без изменений."
    ),
    Language.ENGLISH: (
        "You are an operator's assistant. Rewrite the user's latest message "
        "into a standalone, self-contained QUESTION using the prior chat. "
        "Return only the rewritten question — no commentary. "
        "If no context is needed, return the message unchanged."
    ),
}


def needs_rewrite(message: str) -> bool:
    """Heuristic — return True if the LLM rewrite is worth attempting."""
    text = (message or "").strip()
    if not text:
        return False
    words = text.split()
    # Very short → likely follow-up ("10 kg", "ha", "Toshkentga")
    if len(words) <= 3:
        return True
    # Starts with a follow-up token
    first = words[0].lower().strip(",.?!;:")
    if first in _FOLLOWUP_HINTS:
        return True
    # No question word, no standalone marker, and short-ish → likely a follow-up.
    return "?" not in text and not _STANDALONE_HINTS.search(text) and len(words) <= 6


def _format_history(history: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for turn in history:
        role = turn.get("role", "user")
        text = (turn.get("text") or "").strip().replace("\n", " ")
        if not text:
            continue
        tag = "USER" if role == "user" else "BOT"
        lines.append(f"{tag}: {text}")
    return "\n".join(lines)


class GeminiContextResolver(IContextResolver):
    BASE = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self) -> None:
        s = get_settings()
        self._model = s.GEMINI_CHAT_MODEL
        self._enabled = s.CONTEXT_REWRITE_ENABLED

    def _api_key(self) -> str:
        key = get_settings().GEMINI_API_KEY
        if not key:
            raise AppException("GEMINI_API_KEY not configured")
        return key

    async def resolve(
        self,
        *,
        message: str,
        history: list[dict[str, Any]],
        language: Language,
    ) -> str:
        msg = (message or "").strip()
        if not msg or not self._enabled:
            return msg
        if not history or not needs_rewrite(msg):
            return msg

        prompt_lang = language if language in _PROMPTS else Language.UZBEK_LATIN
        system_prompt = _PROMPTS[prompt_lang]
        history_block = _format_history(history)
        if not history_block:
            return msg

        user_block = f"{history_block}\nUSER: {msg}\n\nREWRITTEN:"
        url = f"{self.BASE}/{self._model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_block}]}],
            "generationConfig": {
                "temperature": 0.0,
                "maxOutputTokens": 120,
            },
        }
        try:
            async with httpx.AsyncClient(timeout=15.0) as cli:
                resp = await cli.post(
                    url, params={"key": self._api_key()}, json=payload
                )
                if resp.status_code >= 400:
                    logger.warning(
                        f"context resolver HTTP {resp.status_code}: {resp.text[:200]}"
                    )
                    return msg
                data = resp.json()
        except httpx.HTTPError as e:
            logger.warning(f"context resolver HTTP error: {_redact(str(e))}")
            return msg
        except Exception as e:
            logger.warning(f"context resolver failed: {_redact(str(e))}")
            return msg

        rewritten = _extract_text(data).strip().strip('"').strip()
        if not rewritten:
            return msg
        # Defensive cap — never let an LLM hallucinate a 5-paragraph rewrite.
        if len(rewritten) > 500:
            rewritten = rewritten[:500]
        logger.info(f"context rewrite: {msg!r} -> {rewritten!r}")
        return rewritten


def _extract_text(data: dict[str, Any]) -> str:
    candidates = data.get("candidates") or []
    if not candidates:
        return ""
    parts = (candidates[0].get("content") or {}).get("parts") or []
    chunks = [p.get("text", "") for p in parts if isinstance(p, dict)]
    return "".join(chunks)


class OllamaContextResolver(IContextResolver):
    """Local Ollama chat (`POST /api/chat`) — same prompt + heuristic gate."""

    def __init__(self) -> None:
        s = get_settings()
        self._base = s.OLLAMA_BASE_URL.rstrip("/")
        self._model = s.OLLAMA_CHAT_MODEL
        self._enabled = s.CONTEXT_REWRITE_ENABLED

    async def resolve(
        self,
        *,
        message: str,
        history: list[dict[str, Any]],
        language: Language,
    ) -> str:
        msg = (message or "").strip()
        if not msg or not self._enabled:
            return msg
        if not history or not needs_rewrite(msg):
            return msg

        prompt_lang = language if language in _PROMPTS else Language.UZBEK_LATIN
        system_prompt = _PROMPTS[prompt_lang]
        history_block = _format_history(history)
        if not history_block:
            return msg

        url = f"{self._base}/api/chat"
        payload = {
            "model": self._model,
            "stream": False,
            "options": {"temperature": 0.0, "num_predict": 120},
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"{history_block}\nUSER: {msg}\n\nREWRITTEN:",
                },
            ],
        }
        try:
            # Cold model load on first call can blow past 30s; allow 120s.
            async with httpx.AsyncClient(timeout=120.0) as cli:
                resp = await cli.post(url, json=payload)
                if resp.status_code >= 400:
                    logger.warning(
                        f"ollama resolver HTTP {resp.status_code}: {resp.text[:200]}"
                    )
                    return msg
                data = resp.json()
        except Exception as e:
            logger.warning(
                f"ollama resolver failed: {type(e).__name__}: {e or '(empty)'}"
            )
            return msg

        rewritten = (
            ((data.get("message") or {}).get("content") or "").strip().strip('"').strip()
        )
        if not rewritten:
            return msg
        if len(rewritten) > 500:
            rewritten = rewritten[:500]
        logger.info(f"context rewrite (ollama): {msg!r} -> {rewritten!r}")
        return rewritten


class NullContextResolver(IContextResolver):
    """No-op resolver. Returns the message unchanged. Used when LLM disabled."""

    async def resolve(
        self,
        *,
        message: str,
        history: list[dict[str, Any]],
        language: Language,
    ) -> str:
        return message


def build_context_resolver() -> IContextResolver:
    s = get_settings()
    if not s.CONTEXT_REWRITE_ENABLED:
        return NullContextResolver()

    provider = s.CONTEXT_RESOLVER_PROVIDER
    if provider == "gemini":
        if not s.GEMINI_API_KEY:
            logger.warning("CONTEXT_RESOLVER_PROVIDER=gemini but no GEMINI_API_KEY — using NullResolver")
            return NullContextResolver()
        return GeminiContextResolver()
    if provider == "ollama":
        return OllamaContextResolver()
    if provider == "openai":
        # Reuse the OpenAI-compatible chat path lazily to avoid circular import.
        from app.services.ai.context_resolver_openai import OpenAIContextResolver
        return OpenAIContextResolver()
    logger.warning(f"Unknown CONTEXT_RESOLVER_PROVIDER={provider!r} — using NullResolver")
    return NullContextResolver()
