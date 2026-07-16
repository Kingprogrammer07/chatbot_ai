"""BrainService escalation (unknown → admin) + shortcut + embed-failure branches."""
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.services.ai.intent_classifier import IntentClassifier
from app.services.ai.language_detector import LanguageDetector
from app.services.knowledge.brain_service import BrainService
from app.services.messaging.message_builder import MessageBuilder


class _Sess:
    async def __aenter__(self):
        return None

    async def __aexit__(self, *a):
        return False


class _SessionStub:
    async def hit_rate_limit(self, user_id):
        return False

    async def get_language(self, user_id):
        return None

    async def set_language(self, user_id, language):
        return None

    async def mark_introduced(self, user_id):
        return None

    async def append_history(self, user_id, role, text):
        return None

    async def get_history(self, user_id, limit=6):
        return []


@pytest.fixture
def patched(monkeypatch):
    monkeypatch.setattr("app.services.knowledge.brain_service.db_session", lambda: _Sess())
    monkeypatch.setattr(
        "app.repositories.user_repository.UserRepository.get_or_create",
        AsyncMock(return_value={"id": "u", "is_introduced": True}),
    )
    monkeypatch.setattr(
        "app.repositories.knowledge_repository.KnowledgeRepository.find_similar",
        AsyncMock(return_value=[]),  # no KB hit → escalate
    )
    monkeypatch.setattr(
        "app.repositories.knowledge_repository.KnowledgeRepository.increment_use_count",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "app.repositories.conversation_repository.ConversationRepository.log",
        AsyncMock(return_value=None),
    )
    create = AsyncMock(return_value={"id": "pending-1"})
    monkeypatch.setattr(
        "app.repositories.pending_repository.PendingRepository.create", create
    )
    redis = AsyncMock()
    monkeypatch.setattr("app.services.knowledge.brain_service.get_redis", lambda: redis)
    monkeypatch.setattr("app.services.knowledge.brain_service.publish", AsyncMock(return_value=1))
    return create


def _svc(admin, embed=None):
    if embed is None:
        embed = AsyncMock()
        embed.embed = AsyncMock(return_value=[0.0] * 1536)
    return BrainService(
        language_detector=LanguageDetector(),
        intent_classifier=IntentClassifier(),
        embedding_service=embed,
        session_service=_SessionStub(),
        message_builder=MessageBuilder(),
        admin_notifier=admin,
    )


async def test_unknown_escalates_and_stays_silent(patched):
    admin = AsyncMock()
    admin.notify_unknown = AsyncMock(return_value=555)
    out = await _svc(admin).process_message(
        user_id=7, message="Please explain the customs clearance process in detail"
    )
    assert out.should_send is False
    assert out.text == ""
    admin.notify_unknown.assert_awaited_once()
    patched.assert_awaited_once()  # a pending row was created


async def test_embedding_failure_is_silent_and_no_escalation(patched):
    admin = AsyncMock()
    admin.notify_unknown = AsyncMock(return_value=1)
    embed = AsyncMock()
    embed.embed = AsyncMock(side_effect=RuntimeError("provider down"))
    out = await _svc(admin, embed=embed).process_message(
        user_id=7, message="Please explain the customs clearance process in detail"
    )
    assert out.should_send is False
    admin.notify_unknown.assert_not_awaited()  # failed before the escalation step


async def test_greeting_shortcut_no_escalation(patched):
    admin = AsyncMock()
    admin.notify_unknown = AsyncMock()
    out = await _svc(admin).process_message(user_id=7, message="salom")
    assert out.should_send
    admin.notify_unknown.assert_not_awaited()
