"""OpenAI / OpenAI-compatible chat-based context resolver.

Same prompts and heuristic gate as `GeminiContextResolver`. Uses the OpenAI
async SDK so any compatible base URL (including Kimi/Moonshot) works as long
as `OPENAI_API_KEY` (and optional `OPENAI_BASE_URL`) is configured.
"""
from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.logging import logger
from app.services.ai.context_resolver import _PROMPTS, _format_history, needs_rewrite
from app.services.ai.interfaces.i_context_resolver import IContextResolver
from app.services.ai.language import Language


class OpenAIContextResolver(IContextResolver):
    def __init__(self) -> None:
        s = get_settings()
        self._enabled = s.CONTEXT_REWRITE_ENABLED
        # Reuse OPENAI_BASE_URL so this also works against Kimi etc.
        self._base_url = s.OPENAI_BASE_URL or None
        # Pick a sensible chat model — fall back if user didn't override.
        self._model = "gpt-4o-mini"
        self._client = None

    def _ensure_client(self):
        if self._client is None:
            from openai import AsyncOpenAI

            api_key = get_settings().OPENAI_API_KEY
            if not api_key:
                raise AppException("OPENAI_API_KEY not configured")
            kwargs: dict[str, Any] = {"api_key": api_key}
            if self._base_url:
                kwargs["base_url"] = self._base_url
            self._client = AsyncOpenAI(**kwargs)
        return self._client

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

        try:
            client = self._ensure_client()
            resp = await client.chat.completions.create(
                model=self._model,
                temperature=0.0,
                max_tokens=120,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": f"{history_block}\nUSER: {msg}\n\nREWRITTEN:",
                    },
                ],
            )
            rewritten = (resp.choices[0].message.content or "").strip().strip('"').strip()
        except Exception as e:
            logger.warning(f"openai resolver failed: {e}")
            return msg

        if not rewritten:
            return msg
        if len(rewritten) > 500:
            rewritten = rewritten[:500]
        logger.info(f"context rewrite (openai): {msg!r} -> {rewritten!r}")
        return rewritten
