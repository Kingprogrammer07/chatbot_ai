"""Admin reply → KB row. Single responsibility."""
from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

import json

from app.core.database import db_session
from app.core.logging import logger
from app.core.redis_client import Channels, get_redis, pending_msg_key, publish
from app.repositories.knowledge_repository import KnowledgeRepository
from app.repositories.pending_repository import PendingRepository
from app.services.ai.language import Language

if TYPE_CHECKING:
    from app.services.ai.interfaces.i_embedding_service import IEmbeddingService


def _kb_payload_from_pending(
    pending: dict, answer: str, embedding: list[float], admin_username: str
) -> dict:
    """Build a knowledge_base row from the pending question + admin answer.

    The original-language fields are populated; other languages stay NULL until a
    background translation pass fills them in. Embedding is computed from the
    original question so semantic search keys off the user's own phrasing.
    """
    lang_value = pending["original_language"]
    try:
        language = Language(lang_value)
    except ValueError:
        language = Language.UZBEK_LATIN

    payload: dict = {
        "question_original": pending["original_message"],
        "question_embedding": embedding,
        "source": "admin_taught",
        "confidence_score": 1.0,
        "use_count": 0,
        "is_active": True,
        "created_by": admin_username,
        "updated_by": admin_username,
    }

    if language is Language.UZBEK_LATIN:
        payload["question_uz"] = pending["original_message"]
        payload["answer_uz"] = answer
    elif language is Language.UZBEK_CYRILLIC:
        payload["question_uz_cyr"] = pending["original_message"]
        payload["answer_uz_cyr"] = answer
    elif language is Language.RUSSIAN:
        payload["question_ru"] = pending["original_message"]
        payload["answer_ru"] = answer
    elif language is Language.ENGLISH:
        payload["question_en"] = pending["original_message"]
        payload["answer_en"] = answer
    else:
        payload["question_uz"] = pending["original_message"]
        payload["answer_uz"] = answer

    return payload


class LearningService:
    def __init__(self, embedding_service: "IEmbeddingService") -> None:
        self.embedding_service = embedding_service

    async def learn_from_admin_reply(
        self,
        *,
        admin_message_id: int,
        admin_reply_text: str,
        admin_username: str,
    ) -> UUID | None:
        if not admin_reply_text or not admin_reply_text.strip():
            return None

        # 1. Find pending — first try Redis fast-path, then DB.
        pending = None
        try:
            redis = get_redis()
            cached = await redis.get(pending_msg_key(admin_message_id))
            if cached:
                async with db_session() as session:
                    pending = await PendingRepository(session).get(UUID(cached))
        except Exception as e:
            logger.warning(f"Redis pending lookup failed: {e}")

        if pending is None:
            async with db_session() as session:
                pending = await PendingRepository(session).get_by_admin_message(
                    admin_message_id
                )

        if pending is None:
            logger.info(
                f"learn_from_admin_reply: no pending for admin_msg_id={admin_message_id}"
            )
            return None
        if pending.get("status") != "waiting":
            logger.info(
                f"learn_from_admin_reply: pending already {pending.get('status')} "
                f"id={pending.get('id')}"
            )
            return None

        # 2. Embed the original question.
        try:
            embedding = await self.embedding_service.embed(pending["original_message"])
        except Exception as e:
            logger.error(f"Embedding failed during learning: {e}")
            return None

        # 3. Insert KB row + mark pending answered.
        kb_data = _kb_payload_from_pending(
            pending=pending,
            answer=admin_reply_text.strip(),
            embedding=embedding,
            admin_username=admin_username,
        )

        async with db_session() as session:
            kb_repo = KnowledgeRepository(session)
            knowledge = await kb_repo.create(kb_data)
            knowledge_id: UUID = knowledge["id"]

            pending_repo = PendingRepository(session)
            await pending_repo.mark_answered(
                pending_id=pending["id"],
                answer=admin_reply_text.strip(),
                answered_by=admin_username,
                knowledge_id=knowledge_id,
            )

        # 4. Drop the Redis pointer — pending is resolved.
        try:
            await get_redis().delete(pending_msg_key(admin_message_id))
        except Exception as e:
            logger.warning(f"Redis pending cleanup failed: {e}")

        # 5. Notify panel WS subscribers.
        try:
            await publish(
                Channels.PENDING_ANSWERED,
                json.dumps(
                    {
                        "pending_id": str(pending["id"]),
                        "knowledge_id": str(knowledge_id),
                        "answered_by": admin_username,
                    }
                ),
            )
        except Exception as e:
            logger.warning(f"pubsub publish PENDING_ANSWERED failed: {e}")

        logger.info(
            f"Learned new KB row id={knowledge_id} from admin={admin_username} "
            f"pending_id={pending['id']}"
        )
        return knowledge_id
