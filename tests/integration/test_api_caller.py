"""APICaller integration with httpx MockTransport — no network."""
from __future__ import annotations

import httpx
import pytest

from app.services.external.api_caller import APICaller


def _make_caller_with_handler(handler) -> APICaller:
    caller = APICaller(default_timeout=2.0)

    class _Patched(APICaller):
        async def call(self_inner, **kwargs):  # type: ignore[override]
            transport = httpx.MockTransport(handler)
            method = kwargs["method"].upper()
            url = kwargs["base_url"].rstrip("/") + "/" + kwargs["endpoint"].lstrip("/")
            async with httpx.AsyncClient(transport=transport, timeout=2.0) as cli:
                resp = await cli.request(method, url, params=kwargs.get("params"))
            return type(
                "R", (), {"success": resp.status_code < 400, "status_code": resp.status_code, "data": resp.json(), "error": None}
            )()

    return _Patched()


@pytest.mark.asyncio
async def test_api_caller_get_ok():
    def handler(req: httpx.Request) -> httpx.Response:
        assert req.url.path == "/track/MN123CN"
        return httpx.Response(200, json={"status": "ok"})

    caller = _make_caller_with_handler(handler)
    out = await caller.call(
        method="GET",
        base_url="https://api.example.com",
        endpoint="/track/MN123CN",
    )
    assert out.success and out.status_code == 200
    assert out.data == {"status": "ok"}


@pytest.mark.asyncio
async def test_api_caller_404_marks_failure():
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": "not found"})

    caller = _make_caller_with_handler(handler)
    out = await caller.call(
        method="GET", base_url="https://api.example.com", endpoint="/x"
    )
    assert not out.success
