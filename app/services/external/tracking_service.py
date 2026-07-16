"""ExternalAPIService — picks config by trigger_keywords, calls API, formats.

For Phase 2 the tracking flow is the only intent that fires this service. Adding
a new external intent = a new external_api_configs row (admin panel). Code changes
are not required for new endpoints.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.database import db_session
from app.core.logging import logger
from app.repositories.api_config_repository import APIConfigRepository
from app.services.ai.language import Language
from app.services.external.api_caller import APICaller
from app.services.external.response_formatter import format_response

TRACKING_CODE_RE = re.compile(r"\b[A-Z]{2,3}[0-9]{6,15}[A-Z]{0,2}\b")


@dataclass
class ExternalAPIResult:
    handled: bool
    text: str = ""
    config_name: str | None = None


class ExternalAPIService:
    def __init__(self, api_caller: APICaller | None = None) -> None:
        self.api_caller = api_caller or APICaller()

    async def try_handle(self, *, message: str, language: Language) -> ExternalAPIResult:
        """Returns ExternalAPIResult(handled=True, text=...) when a config matched.

        On no match or failure → handled=False; caller falls back to KB/escalate.
        """
        if not message:
            return ExternalAPIResult(handled=False)

        async with db_session() as session:
            configs = await APIConfigRepository(session).list_active()

        config = self._match_config(message, configs)
        if not config:
            return ExternalAPIResult(handled=False)

        endpoint = self._render_endpoint(
            template=config.get("endpoint_template") or "",
            message=message,
        )
        if endpoint is None:
            logger.info(f"External API matched but missing required value, config={config['name']}")
            return ExternalAPIResult(handled=False, config_name=config["name"])

        try:
            result = await self.api_caller.call(
                method="GET",
                base_url=config["base_url"],
                endpoint=endpoint,
                auth_type=config.get("auth_type"),
                auth_value=config.get("auth_value"),
                timeout=float(config.get("timeout_seconds") or 10),
            )
        except Exception as e:
            logger.error(f"External API call failed name={config['name']}: {e}")
            return ExternalAPIResult(handled=False, config_name=config["name"])

        if not result.success:
            logger.info(
                f"External API non-2xx config={config['name']} "
                f"status={result.status_code}"
            )
            return ExternalAPIResult(handled=False, config_name=config["name"])

        text = format_response(
            raw=result.data,
            response_mapping=config.get("response_mapping") or {},
            language=language,
        )
        return ExternalAPIResult(handled=bool(text), text=text, config_name=config["name"])

    @staticmethod
    def _match_config(message: str, configs: list[dict]) -> dict | None:
        msg_lower = message.lower()
        for cfg in configs:
            keywords = [k for k in (cfg.get("trigger_keywords") or []) if isinstance(k, str)]
            if not keywords:
                continue
            if any(k.lower() in msg_lower for k in keywords):
                return cfg
        return None

    @staticmethod
    def _render_endpoint(*, template: str, message: str) -> str | None:
        """Substitutes {code} (and friends) in endpoint template from message regex."""
        if not template:
            return ""
        if "{code}" in template:
            m = TRACKING_CODE_RE.search(message.upper())
            if not m:
                return None
            return template.replace("{code}", m.group(0))
        return template
