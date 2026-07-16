"""Generic async HTTP caller. Auth types: none/bearer/api_key/basic."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from app.core.exceptions import ExternalAPIError
from app.core.logging import logger


@dataclass
class APICallResult:
    success: bool
    status_code: int = 0
    data: Any = None
    error: str | None = None


class APICaller:
    """Performs HTTP requests with auth applied. No business logic — pure transport."""

    def __init__(self, default_timeout: float = 10.0) -> None:
        self.default_timeout = default_timeout

    async def call(
        self,
        *,
        method: str,
        base_url: str,
        endpoint: str,
        auth_type: str | None = None,
        auth_value: str | None = None,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> APICallResult:
        url = base_url.rstrip("/") + "/" + endpoint.lstrip("/")
        headers, basic_auth, query_extra = self._auth_pieces(auth_type, auth_value)
        merged_params = {**(params or {}), **query_extra}

        try:
            async with httpx.AsyncClient(timeout=timeout or self.default_timeout) as cli:
                resp = await cli.request(
                    method=method.upper(),
                    url=url,
                    headers=headers,
                    params=merged_params or None,
                    json=json_body,
                    auth=basic_auth,
                )
        except httpx.TimeoutException as e:
            logger.warning(f"API timeout {url}: {e}")
            raise ExternalAPIError(f"API timeout: {url}") from e
        except httpx.HTTPError as e:
            logger.error(f"API HTTP error {url}: {e}")
            raise ExternalAPIError(f"API HTTP error: {e}") from e

        if resp.status_code >= 400:
            return APICallResult(
                success=False,
                status_code=resp.status_code,
                error=f"HTTP {resp.status_code}",
                data=self._safe_json(resp),
            )
        return APICallResult(
            success=True,
            status_code=resp.status_code,
            data=self._safe_json(resp),
        )

    @staticmethod
    def _safe_json(resp: httpx.Response) -> Any:
        try:
            return resp.json()
        except ValueError:
            return resp.text

    @staticmethod
    def _auth_pieces(
        auth_type: str | None, auth_value: str | None
    ) -> tuple[dict[str, str], httpx.BasicAuth | None, dict[str, str]]:
        if not auth_type or auth_type == "none" or not auth_value:
            return {}, None, {}
        a = auth_type.lower()
        if a == "bearer":
            return {"Authorization": f"Bearer {auth_value}"}, None, {}
        if a in ("api_key", "header"):
            # auth_value format: "Header-Name: value" OR plain value (defaults to X-API-Key)
            if ":" in auth_value:
                name, _, val = auth_value.partition(":")
                return {name.strip(): val.strip()}, None, {}
            return {"X-API-Key": auth_value}, None, {}
        if a == "query":
            # auth_value format: "param=value"
            if "=" in auth_value:
                k, _, v = auth_value.partition("=")
                return {}, None, {k.strip(): v.strip()}
            return {}, None, {"api_key": auth_value}
        if a == "basic":
            # auth_value format "user:pass"
            if ":" in auth_value:
                u, _, p = auth_value.partition(":")
                return {}, httpx.BasicAuth(u, p), {}
            return {}, None, {}
        logger.warning(f"Unknown auth_type={auth_type!r}, sending no auth")
        return {}, None, {}
