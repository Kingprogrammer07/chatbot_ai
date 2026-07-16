"""Formats raw API JSON via response_mapping (JSONPath-lite) → per-language template.

response_mapping example:
{
  "status": "$.data.status",
  "location": "$.data.current_location",
  "expected_date": "$.data.eta",
  "template_uz": "Yuk holati: {status}\\nJoylashuv: {location}",
  "template_uz_cyr": "...",
  "template_ru": "...",
  "template_en": "..."
}
"""
from __future__ import annotations

from typing import Any

from app.core.logging import logger
from app.services.ai.language import Language

LANGUAGE_TEMPLATE_KEYS: dict[Language, str] = {
    Language.UZBEK_LATIN: "template_uz",
    Language.UZBEK_CYRILLIC: "template_uz_cyr",
    Language.RUSSIAN: "template_ru",
    Language.ENGLISH: "template_en",
}


def _resolve_jsonpath(data: Any, path: str) -> Any:
    """Tiny JSONPath subset: '$.a.b[0].c' / 'a.b'. Returns None if missing."""
    if not path or data is None:
        return None
    if path.startswith("$"):
        path = path[1:].lstrip(".")
    cur: Any = data
    for raw in path.split("."):
        if not raw:
            continue
        # Handle list index e.g. items[0]
        token = raw
        while "[" in token and token.endswith("]"):
            key, _, idx = token.partition("[")
            idx = idx.rstrip("]")
            if key:
                cur = cur.get(key) if isinstance(cur, dict) else None
            try:
                cur = cur[int(idx)] if cur is not None else None
            except (ValueError, IndexError, TypeError):
                return None
            token = ""
        if token:
            cur = cur.get(token) if isinstance(cur, dict) else None
        if cur is None:
            return None
    return cur


def format_response(
    raw: Any,
    response_mapping: dict[str, Any],
    language: Language,
    *,
    fallback_text: str = "",
) -> str:
    """Apply mapping to raw JSON, then render the language-specific template."""
    if not response_mapping:
        return fallback_text or str(raw)

    fields: dict[str, Any] = {}
    for key, path in response_mapping.items():
        if key.startswith("template_"):
            continue
        if not isinstance(path, str):
            fields[key] = path
            continue
        value = _resolve_jsonpath(raw, path)
        fields[key] = value if value is not None else "—"

    tpl_key = LANGUAGE_TEMPLATE_KEYS.get(language)
    template: str | None = None
    if tpl_key:
        template = response_mapping.get(tpl_key)
    if not template:
        template = (
            response_mapping.get("template_en")
            or response_mapping.get("template_uz")
            or fallback_text
        )
    if not template:
        return ", ".join(f"{k}: {v}" for k, v in fields.items())

    try:
        return template.format(**fields)
    except KeyError as e:
        logger.warning(f"response template missing field {e}; mapping keys={list(fields)}")
        return template
