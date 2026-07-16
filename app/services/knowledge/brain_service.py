"""Orchestrator. Composes services in order. ZERO domain logic in this file."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from app.core.config import get_settings
from app.core.database import db_session
from app.core.logging import logger
from app.core.redis_client import Channels, get_redis, pending_msg_key, publish
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.knowledge_repository import KnowledgeRepository
from app.repositories.pending_repository import PendingRepository
from app.repositories.user_repository import UserRepository
from app.services.ai.intent_classifier import Intent, IntentClassifier
from app.services.ai.interfaces.i_context_resolver import IContextResolver
from app.services.ai.interfaces.i_embedding_service import IEmbeddingService
from app.services.ai.interfaces.i_language_detector import ILanguageDetector
from app.services.ai.language import Language
from app.services.messaging.message_builder import MessageBuilder
from app.services.messaging.response_templates import TemplateKey
from app.services.session.session_service import SessionService

if TYPE_CHECKING:
    from app.services.external.tracking_service import ExternalAPIService
    from app.services.media.media_router import MediaRouter
    from app.services.messaging.admin_notifier import AdminNotifier


@dataclass
class BrainResponse:
    text: str
    should_send: bool
    language: Language
    knowledge_id: UUID | None = None
    intent: Intent | None = None


class BrainService:
    def __init__(
        self,
        language_detector: ILanguageDetector,
        intent_classifier: IntentClassifier,
        embedding_service: IEmbeddingService,
        session_service: SessionService,
        message_builder: MessageBuilder,
        admin_notifier: AdminNotifier,
        external_api_service: ExternalAPIService | None = None,
        media_router: MediaRouter | None = None,
        context_resolver: IContextResolver | None = None,
    ) -> None:
        self.language_detector = language_detector
        self.intent_classifier = intent_classifier
        self.embedding_service = embedding_service
        self.session_service = session_service
        self.message_builder = message_builder
        self.admin_notifier = admin_notifier
        self.external_api_service = external_api_service
        self.media_router = media_router
        self.context_resolver = context_resolver
        self._settings = get_settings()

    async def process_message(
        self,
        *,
        user_id: int,
        message: str,
        username: str | None = None,
    ) -> BrainResponse:
        response = await self._process(
            user_id=user_id, message=message, username=username
        )
        # Record turn after we know what was sent. History is purely advisory —
        # any failure here must NEVER affect the user-facing flow.
        try:
            await self.session_service.append_history(user_id, "user", message)
            if response.should_send and response.text:
                await self.session_service.append_history(
                    user_id, "bot", response.text
                )
        except Exception as e:
            logger.warning(f"history append failed user_id={user_id}: {e}")
        return response

    async def _process(
        self,
        *,
        user_id: int,
        message: str,
        username: str | None,
    ) -> BrainResponse:
        start = time.perf_counter()

        # 1. Rate limit
        if await self.session_service.hit_rate_limit(user_id):
            logger.info(f"Rate limit hit for user_id={user_id}")
            return BrainResponse(text="", should_send=False, language=Language.UNKNOWN)

        # 2. Detect language + cache in session
        language = self.language_detector.detect(message)
        if language is Language.UNKNOWN:
            language = (
                await self.session_service.get_language(user_id) or Language.UZBEK_LATIN
            )
        else:
            await self.session_service.set_language(user_id, language)

        # 3. Intent
        intent = self.intent_classifier.classify(message)

        # 4. User row + intro flag
        async with db_session() as session:
            # get_or_create also bumps message_count + last_seen in one UPDATE.
            user = await UserRepository(session).get_or_create(user_id, username=username)
            is_introduced = bool(user.get("is_introduced"))

        # 5. Conversational shortcuts (greeting, thanks, goodbye)
        if intent is Intent.GREETING:
            if not is_introduced:
                async with db_session() as session:
                    await UserRepository(session).mark_introduced(user_id)
                await self.session_service.mark_introduced(user_id)
                template = TemplateKey.GREETING_FIRST
            else:
                template = TemplateKey.GREETING_REPEAT
            text = self.message_builder.from_template(template, language)
            await self._log_conversation(
                user_id=user_id,
                language=language,
                intent=intent,
                response_time_ms=int((time.perf_counter() - start) * 1000),
            )
            return BrainResponse(
                text=text, should_send=bool(text), language=language, intent=intent
            )

        if intent is Intent.THANKS:
            text = self.message_builder.from_template(TemplateKey.THANKS_REPLY, language)
            await self._log_conversation(
                user_id=user_id,
                language=language,
                intent=intent,
                response_time_ms=int((time.perf_counter() - start) * 1000),
            )
            return BrainResponse(text=text, should_send=True, language=language, intent=intent)

        if intent is Intent.GOODBYE:
            text = self.message_builder.from_template(TemplateKey.GOODBYE, language)
            await self._log_conversation(
                user_id=user_id,
                language=language,
                intent=intent,
                response_time_ms=int((time.perf_counter() - start) * 1000),
            )
            return BrainResponse(text=text, should_send=True, language=language, intent=intent)

        # 6. Tracking / external API branch
        if intent is Intent.TRACKING and self.external_api_service is not None:
            try:
                ext = await self.external_api_service.try_handle(
                    message=message, language=language
                )
            except Exception as e:
                logger.error(f"External API service error user_id={user_id}: {e}")
                ext = None

            if ext and ext.handled and ext.text:
                await self._log_conversation(
                    user_id=user_id,
                    language=language,
                    intent=intent,
                    response_time_ms=int((time.perf_counter() - start) * 1000),
                )
                return BrainResponse(
                    text=ext.text, should_send=True, language=language, intent=intent
                )
            # Tracking matched but lookup failed → use TRACKING_NOT_FOUND template,
            # only when a tracking config exists (config_name set).
            if ext is not None and ext.config_name:
                text = self.message_builder.from_template(
                    TemplateKey.TRACKING_NOT_FOUND, language
                )
                return BrainResponse(
                    text=text, should_send=True, language=language, intent=intent
                )

        # 7. Contextual query rewrite — short follow-ups ("10 kg", "Toshkentga-chi?")
        # become self-contained queries based on the last few turns.
        search_query = message
        if self.context_resolver is not None:
            try:
                history = await self.session_service.get_history(user_id)
                search_query = await self.context_resolver.resolve(
                    message=message, history=history, language=language
                ) or message
            except Exception as e:
                logger.warning(f"context resolve failed user_id={user_id}: {e}")
                search_query = message

        # 8. Embedding-based KB lookup
        try:
            embedding = await self.embedding_service.embed(search_query)
        except Exception as e:
            logger.error(f"Embedding error for user_id={user_id}: {e}")
            return BrainResponse(text="", should_send=False, language=language, intent=intent)

        top = None
        answer_text = ""
        async with db_session() as session:
            kb_repo = KnowledgeRepository(session)
            hits = await kb_repo.find_similar(
                embedding=embedding,
                threshold=self._settings.SIMILARITY_THRESHOLD,
                limit=3,
            )
            if hits:
                candidate = hits[0]
                candidate_answer = self.message_builder.from_knowledge(candidate, language)
                if candidate_answer:
                    # Retrieval + use-count bump share one transaction.
                    await kb_repo.increment_use_count(candidate["id"])
                    top, answer_text = candidate, candidate_answer

        if top and answer_text:
            await self._log_conversation(
                user_id=user_id,
                language=language,
                intent=intent,
                knowledge_id=top["id"],
                response_time_ms=int((time.perf_counter() - start) * 1000),
            )
            return BrainResponse(
                text=answer_text,
                should_send=True,
                language=language,
                knowledge_id=top["id"],
                intent=intent,
            )

        # 9. Unknown — escalate to admin group, stay silent to user.
        # When we rewrote the query, show admins both the rewritten + raw form so
        # they understand what the bot actually searched for.
        if search_query and search_query != message:
            admin_question = f"{search_query}\n\n(asl: {message})"
        else:
            admin_question = message
        admin_message_id = await self.admin_notifier.notify_unknown(
            question=admin_question,
            user_id=user_id,
            username=username,
            user_language=language,
        )
        if admin_message_id is not None:
            # Store the rewritten query as the canonical question so that when an
            # admin teaches an answer, the resulting KB row matches future asks.
            async with db_session() as session:
                pending_row = await PendingRepository(session).create(
                    {
                        "original_user_id": user_id,
                        "original_username": username,
                        "original_message": search_query or message,
                        "original_language": language.value,
                        "admin_group_id": self._settings.ADMIN_GROUP_ID,
                        "admin_message_id": admin_message_id,
                    }
                )
            # Mirror the DB row in Redis so the admin-reply learning fast-path
            # (pending:msg:{group_msg_id} → pending uuid) actually resolves.
            try:
                await get_redis().set(
                    pending_msg_key(admin_message_id),
                    str(pending_row["id"]),
                    ex=self._settings.PENDING_QUESTION_TTL,
                )
            except Exception as e:
                logger.warning(f"pending Redis pointer set failed: {e}")
            try:
                await publish(
                    Channels.PENDING_NEW,
                    json.dumps(
                        {
                            "id": str(pending_row["id"]),
                            "user_id": user_id,
                            "username": username,
                            "language": language.value,
                            "admin_message_id": admin_message_id,
                        }
                    ),
                )
            except Exception as e:
                logger.warning(f"pubsub publish PENDING_NEW failed: {e}")

        await self._log_conversation(
            user_id=user_id,
            language=language,
            intent=intent,
            response_time_ms=int((time.perf_counter() - start) * 1000),
        )

        return BrainResponse(
            text="", should_send=False, language=language, intent=intent
        )

    async def process_media(
        self,
        *,
        user_id: int,
        file_path: str,
        username: str | None = None,
    ) -> BrainResponse:
        """Extract text from file via MediaRouter, then run process_message on it."""
        if self.media_router is None:
            logger.warning("MediaRouter not configured; ignoring media")
            return BrainResponse(text="", should_send=False, language=Language.UNKNOWN)

        try:
            result = await self.media_router.process(file_path)
        except Exception as e:
            logger.error(f"Media route error user_id={user_id}: {e}")
            return BrainResponse(text="", should_send=False, language=Language.UNKNOWN)

        if not result.success or not result.text:
            logger.info(
                f"Media yielded no text user_id={user_id} error={result.error!r}"
            )
            return BrainResponse(text="", should_send=False, language=Language.UNKNOWN)

        return await self.process_message(
            user_id=user_id, message=result.text, username=username
        )

    async def _log_conversation(
        self,
        *,
        user_id: int,
        language: Language,
        intent: Intent,
        knowledge_id: UUID | None = None,
        response_time_ms: int | None = None,
    ) -> None:
        try:
            async with db_session() as session:
                await ConversationRepository(session).log(
                    {
                        "telegram_user_id": user_id,
                        "message_text": None,  # PII — do not store full text
                        "direction": "in",
                        "language": language.value,
                        "knowledge_id": knowledge_id,
                        "intent": intent.value,
                        "response_time_ms": response_time_ms,
                    }
                )
        except Exception as e:
            logger.error(f"Conversation log failed: {e}")
