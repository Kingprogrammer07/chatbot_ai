"""Admin reply → KB row. Single responsibility."""
from __future__ import annotations

import asyncio
import json
from typing import TYPE_CHECKING
from uuid import UUID

from app.core.database import db_session
from app.core.logging import logger
from app.core.redis_client import Channels, get_redis, pending_msg_key, publish
from app.repositories.knowledge_repository import KnowledgeRepository
from app.repositories.pending_repository import PendingRepository
from app.services.ai.language import (
    SUPPORTED,
    Language,
    kb_answer_field,
    kb_question_field,
)

if TYPE_CHECKING:
    from app.services.ai.interfaces.i_embedding_service import IEmbeddingService
    from app.services.ai.interfaces.i_translator import ITranslator


def _pending_language(pending: dict) -> Language:
    try:
        language = Language(pending["original_language"])
    except (ValueError, KeyError):
        return Language.UZBEK_LATIN
    return language if language in SUPPORTED else Language.UZBEK_LATIN


def _unique_nonempty(values: object, *, fallback: str) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for v in values:  # type: ignore[union-attr]
        text = (v or "").strip()
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return out or [fallback]


async def build_multilingual_kb_payload(
    *,
    pending: dict,
    answer: str,
    admin_username: str,
    translator: ITranslator,
    embedding_service: IEmbeddingService,
) -> dict | None:
    """Build a knowledge_base row, translating the Q/A into all supported languages.

    The question + answer are translated into uz / uz_cyr / ru / en (best-effort;
    any language the translator can't produce is simply left NULL). The embedding is
    computed from the combined question variants so a query in any language can match.
    Returns None if embedding fails. With the NullTranslator this reduces to the
    original-language-only behavior.
    """
    original_q = pending["original_message"]
    language = _pending_language(pending)

    # Best-effort translation of both the question and the answer, concurrently.
    q_by_lang, a_by_lang = await asyncio.gather(
        translator.translate_all(text=original_q, source=language),
        translator.translate_all(text=answer, source=language),
    )

    # Embed the combined (deduplicated) question variants for cross-language recall.
    combined_question = "\n".join(_unique_nonempty(q_by_lang.values(), fallback=original_q))
    try:
        embedding = await embedding_service.embed(combined_question)
    except Exception as e:
        logger.error(f"Embedding failed during learning: {e}")
        return None

    payload: dict = {
        "question_original": original_q,
        "question_embedding": embedding,
        "source": "admin_taught",
        "confidence_score": 1.0,
        "use_count": 0,
        "is_active": True,
        "created_by": admin_username,
        "updated_by": admin_username,
    }
    for lang, q_text in q_by_lang.items():
        field = kb_question_field(lang)
        if field and q_text:
            payload[field] = q_text
    for lang, a_text in a_by_lang.items():
        field = kb_answer_field(lang)
        if field and a_text:
            payload[field] = a_text

    # Guarantee the source-language columns are always present, even if the
    # translator returned nothing.
    src_q = kb_question_field(language)
    if src_q and not payload.get(src_q):
        payload[src_q] = original_q
    src_a = kb_answer_field(language)
    if src_a and not payload.get(src_a):
        payload[src_a] = answer

    return payload


class LearningService:
    def __init__(
        self,
        embedding_service: IEmbeddingService,
        translator: ITranslator,
    ) -> None:
        self.embedding_service = embedding_service
        self.translator = translator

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

        # 2. Build the multilingual KB row (translate Q/A into all languages + embed).
        #    Degrades to original-language only when translation is unavailable.
        kb_data = await build_multilingual_kb_payload(
            pending=pending,
            answer=admin_reply_text.strip(),
            admin_username=admin_username,
            translator=self.translator,
            embedding_service=self.embedding_service,
        )
        if kb_data is None:
            return None

        # 3. Insert KB row + mark pending answered.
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
