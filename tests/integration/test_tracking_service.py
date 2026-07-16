"""ExternalAPIService keyword match + endpoint render + format. Mocks DB + httpx."""
from __future__ import annotations

import pytest

from app.services.ai.language import Language
from app.services.external.tracking_service import ExternalAPIService


class _StubAPICaller:
    def __init__(self, response_data) -> None:
        self.response_data = response_data
        self.calls = []

    async def call(self, **kwargs):
        self.calls.append(kwargs)
        from app.services.external.api_caller import APICallResult

        return APICallResult(success=True, status_code=200, data=self.response_data)


@pytest.mark.asyncio
async def test_match_and_format(monkeypatch):
    config = {
        "name": "tracking",
        "base_url": "https://api.example.com",
        "auth_type": "none",
        "auth_value": None,
        "endpoint_template": "/v1/track/{code}",
        "trigger_keywords": ["track", "kuzat"],
        "response_mapping": {
            "status": "$.data.status",
            "loc": "$.data.location",
            "template_uz": "Holat: {status}, joy: {loc}",
            "template_en": "Status: {status}, loc: {loc}",
        },
        "timeout_seconds": 5,
    }

    async def fake_list_active(_self):
        return [config]

    monkeypatch.setattr(
        "app.repositories.api_config_repository.APIConfigRepository.list_active",
        fake_list_active,
    )

    # Patch db_session to a no-op async ctx that yields a dummy.
    class _DummySession:
        async def __aenter__(self):
            return None

        async def __aexit__(self, *a):
            return False

    monkeypatch.setattr(
        "app.services.external.tracking_service.db_session", lambda: _DummySession()
    )

    caller = _StubAPICaller({"data": {"status": "delivered", "location": "Tashkent"}})
    svc = ExternalAPIService(api_caller=caller)
    result = await svc.try_handle(message="track MN12345678CN", language=Language.UZBEK_LATIN)

    assert result.handled
    assert "delivered" in result.text and "Tashkent" in result.text
    assert caller.calls[0]["endpoint"] == "/v1/track/MN12345678CN"


@pytest.mark.asyncio
async def test_no_keyword_match_returns_unhandled(monkeypatch):
    async def fake_list_active(_self):
        return [{"name": "x", "trigger_keywords": ["track"], "base_url": "https://x"}]

    class _DummySession:
        async def __aenter__(self):
            return None

        async def __aexit__(self, *a):
            return False

    monkeypatch.setattr(
        "app.repositories.api_config_repository.APIConfigRepository.list_active",
        fake_list_active,
    )
    monkeypatch.setattr(
        "app.services.external.tracking_service.db_session", lambda: _DummySession()
    )

    svc = ExternalAPIService(api_caller=_StubAPICaller({}))
    result = await svc.try_handle(message="just hello", language=Language.ENGLISH)
    assert not result.handled
