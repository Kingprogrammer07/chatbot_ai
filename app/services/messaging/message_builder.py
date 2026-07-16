"""Builds outbound text from a knowledge row + detected language."""
from __future__ import annotations

from typing import Any

from app.services.ai.language import Language, kb_answer_field
from app.services.messaging.response_templates import TemplateKey, get_template


class MessageBuilder:
    def from_template(self, key: TemplateKey, language: Language, /, **fmt_kwargs) -> str:
        text = get_template(key, language)
        if fmt_kwargs:
            try:
                return text.format(**fmt_kwargs)
            except (KeyError, IndexError):
                return text
        return text

    def from_knowledge(self, knowledge: dict[str, Any], language: Language) -> str:
        """Pick the answer that matches the user's language; fall back gracefully."""
        primary_field = kb_answer_field(language)
        fallback_order = [
            primary_field,
            "answer_uz",
            "answer_uz_cyr",
            "answer_ru",
            "answer_en",
        ]
        for field in fallback_order:
            if field and knowledge.get(field):
                return str(knowledge[field])
        return ""
