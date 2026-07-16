"""End-to-end BrainService.process_message flow with all deps mocked.

Verifies orchestration order: rate-limit → detect → intent → KB hit → response.
"""
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.services.ai.intent_classifier import IntentClassifier
from app.services.ai.language import Language
from app.services.ai.language_detector import LanguageDetector
from app.services.knowledge.brain_service import BrainService
from app.services.messaging.message_builder import MessageBuilder


@pytest.fixture
def patched_db_and_repos(monkeypatch):
    """Patch every DB-touching call BrainService makes."""

    class _Sess:
        async def __aenter__(self):
            return None

        async def __aexit__(self, *a):
            return False

    monkeypatch.setattr(
        "app.services.knowledge.brain_service.db_session", lambda: _Sess()
    )

    user = {"id": "u-id", "is_introduced": True}
    monkeypatch.setattr(
        "app.repositories.user_repository.UserRepository.get_or_create",
        AsyncMock(return_value=user),
    )
    monkeypatch.setattr(
        "app.repositories.user_repository.UserRepository.increment_message_count",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "app.repositories.knowledge_repository.KnowledgeRepository.find_similar",
        AsyncMock(
            return_value=[
                {
                    "id": "kb-id",
                    "answer_uz": "Yetkazib berish narxi 50 000 so'm",
                    "answer_uz_cyr": None,
                    "answer_ru": None,
                    "answer_en": None,
                    "similarity": 0.95,
                }
            ]
        ),
    )
    monkeypatch.setattr(
        "app.repositories.knowledge_repository.KnowledgeRepository.increment_use_count",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "app.repositories.conversation_repository.ConversationRepository.log",
        AsyncMock(return_value=None),
    )
    return user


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


@pytest.mark.asyncio
async def test_kb_hit_returns_answer(patched_db_and_repos):
    embed_service = AsyncMock()
    embed_service.embed = AsyncMock(return_value=[0.0] * 1536)

    admin = AsyncMock()
    admin.notify_unknown = AsyncMock(return_value=42)

    svc = BrainService(
        language_detector=LanguageDetector(),
        intent_classifier=IntentClassifier(),
        embedding_service=embed_service,
        session_service=_SessionStub(),
        message_builder=MessageBuilder(),
        admin_notifier=admin,
    )
    out = await svc.process_message(
        user_id=1, message="Yetkazib berish narxi qancha?"
    )
    assert out.should_send
    assert "50 000" in out.text
    assert out.language == Language.UZBEK_LATIN


@pytest.mark.asyncio
async def test_rate_limited_silent(patched_db_and_repos):
    class _Limited(_SessionStub):
        async def hit_rate_limit(self, user_id):
            return True

    embed_service = AsyncMock()
    embed_service.embed = AsyncMock(return_value=[0.0] * 1536)
    admin = AsyncMock()

    svc = BrainService(
        language_detector=LanguageDetector(),
        intent_classifier=IntentClassifier(),
        embedding_service=embed_service,
        session_service=_Limited(),
        message_builder=MessageBuilder(),
        admin_notifier=admin,
    )
    out = await svc.process_message(user_id=1, message="hello")
    assert not out.should_send
