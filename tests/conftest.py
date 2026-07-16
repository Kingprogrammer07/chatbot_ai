"""Test fixtures. Real DB/Redis tests are opt-in via TEST_DATABASE_URL/TEST_REDIS_URL.

Most unit tests use pure objects + mocks and skip external deps.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Required env so app.core.config loads cleanly during tests.
os.environ.setdefault("SECRET_KEY", "test-secret-key-0123456789abcdef")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://x:y@localhost:5432/x")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("TELEGRAM_API_ID", "1")
os.environ.setdefault("TELEGRAM_API_HASH", "x")
os.environ.setdefault("TELEGRAM_PHONE_NUMBER", "+10000000000")
os.environ.setdefault("ADMIN_GROUP_ID", "-100")
os.environ.setdefault("CELERY_BROKER_URL", "redis://localhost:6379/1")
os.environ.setdefault("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")
os.environ.setdefault("FERNET_KEY", "B4Z7l9yfXwjQ0pJ4V0Aq9o0Cfo9fJ-LxxYQzZkXk0is=")
os.environ.setdefault("EMBEDDING_PROVIDER", "openai")
os.environ.setdefault("OPENAI_API_KEY", "test")


@pytest.fixture
def fake_embedding() -> list[float]:
    return [0.01] * 1536


def pytest_collection_modifyitems(config, items):  # noqa: ARG001
    """Skip DB-marked tests unless TEST_DATABASE_URL is set."""
    needs_db = pytest.mark.skipif(
        os.environ.get("TEST_DATABASE_URL") is None,
        reason="set TEST_DATABASE_URL to run integration DB tests",
    )
    needs_redis = pytest.mark.skipif(
        os.environ.get("TEST_REDIS_URL") is None,
        reason="set TEST_REDIS_URL to run Redis-backed tests",
    )
    for item in items:
        if "db" in item.keywords:
            item.add_marker(needs_db)
        if "redis" in item.keywords:
            item.add_marker(needs_redis)
