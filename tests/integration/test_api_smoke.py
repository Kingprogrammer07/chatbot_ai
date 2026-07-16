"""API contract smoke tests via ASGITransport — no DB needed for these paths."""
from __future__ import annotations

from types import SimpleNamespace

import httpx

from app.api.dependencies import settings_dep
from app.api.main import app
from app.core.config import get_settings


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def test_knowledge_requires_auth():
    async with _client() as c:
        r = await c.get("/api/v1/knowledge/")
    assert r.status_code == 401


async def test_login_rejects_bad_credentials():
    async with _client() as c:
        r = await c.post("/api/v1/auth/login", json={"username": "nope-xyz", "password": "nope-xyz"})
    assert r.status_code == 401


async def test_login_validation_error_envelope():
    async with _client() as c:
        r = await c.post("/api/v1/auth/login", json={})
    assert r.status_code == 422
    assert r.json().get("code") == "validation_error"  # unified error envelope


async def test_login_success_with_overridden_settings():
    real = get_settings()
    app.dependency_overrides[settings_dep] = lambda: SimpleNamespace(
        ADMIN_USERNAME="admin",
        ADMIN_PASSWORD="admin",
        JWT_EXPIRE_MINUTES=real.JWT_EXPIRE_MINUTES,
    )
    try:
        async with _client() as c:
            r = await c.post("/api/v1/auth/login", json={"username": "admin", "password": "admin"})
        assert r.status_code == 200
        assert r.json().get("access_token")
    finally:
        app.dependency_overrides.pop(settings_dep, None)


async def test_health_and_root_open():
    async with _client() as c:
        assert (await c.get("/health")).status_code == 200
        assert (await c.get("/")).status_code == 200
