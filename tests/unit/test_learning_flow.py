"""LearningService.learn_from_admin_reply orchestration (DB/Redis mocked)."""
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.services.ai.translator import NullTranslator
from app.services.knowledge.learning_service import LearningService


class _Sess:
    async def __aenter__(self):
        return None

    async def __aexit__(self, *a):
        return False


def _svc():
    embed = AsyncMock()
    embed.embed = AsyncMock(return_value=[0.1] * 1536)
    return LearningService(embedding_service=embed, translator=NullTranslator())


@pytest.fixture
def patched(monkeypatch):
    monkeypatch.setattr("app.services.knowledge.learning_service.db_session", lambda: _Sess())
    redis = AsyncMock()
    redis.get = AsyncMock(return_value=None)  # force DB fallback path
    redis.delete = AsyncMock()
    redis.set = AsyncMock()
    monkeypatch.setattr("app.services.knowledge.learning_service.get_redis", lambda: redis)
    monkeypatch.setattr("app.services.knowledge.learning_service.publish", AsyncMock(return_value=1))
    return monkeypatch


async def test_empty_reply_returns_none(patched):
    assert await _svc().learn_from_admin_reply(
        admin_message_id=1, admin_reply_text="   ", admin_username="a"
    ) is None


async def test_no_pending_returns_none(patched):
    patched.setattr(
        "app.repositories.pending_repository.PendingRepository.get_by_admin_message",
        AsyncMock(return_value=None),
    )
    assert await _svc().learn_from_admin_reply(
        admin_message_id=1, admin_reply_text="hi", admin_username="a"
    ) is None


async def test_already_answered_does_not_create_kb(patched):
    patched.setattr(
        "app.repositories.pending_repository.PendingRepository.get_by_admin_message",
        AsyncMock(return_value={
            "id": "p1", "status": "answered", "original_message": "q", "original_language": "uz",
        }),
    )
    create = AsyncMock()
    patched.setattr("app.repositories.knowledge_repository.KnowledgeRepository.create", create)
    assert await _svc().learn_from_admin_reply(
        admin_message_id=1, admin_reply_text="hi", admin_username="a"
    ) is None
    create.assert_not_awaited()


async def test_waiting_creates_kb_and_marks_answered(patched):
    patched.setattr(
        "app.repositories.pending_repository.PendingRepository.get_by_admin_message",
        AsyncMock(return_value={
            "id": "p1", "status": "waiting",
            "original_message": "narx qancha", "original_language": "uz",
        }),
    )
    create = AsyncMock(return_value={"id": "kb-99"})
    marked = AsyncMock()
    patched.setattr("app.repositories.knowledge_repository.KnowledgeRepository.create", create)
    patched.setattr("app.repositories.pending_repository.PendingRepository.mark_answered", marked)

    kid = await _svc().learn_from_admin_reply(
        admin_message_id=1, admin_reply_text="50 ming so'm", admin_username="admin"
    )
    assert str(kid) == "kb-99"
    create.assert_awaited_once()
    marked.assert_awaited_once()
