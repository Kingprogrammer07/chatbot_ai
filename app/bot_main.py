"""Telegram userbot entry. Wires DI graph and runs Pyrogram event loop."""
from __future__ import annotations

import asyncio
import signal

from app.core.config import get_settings
from app.core.logging import configure_logging, logger
from app.services.ai.context_resolver import build_context_resolver
from app.services.ai.embedding_service import build_embedding_service
from app.services.ai.intent_classifier import IntentClassifier
from app.services.ai.language_detector import LanguageDetector
from app.services.ai.translator import build_translator
from app.services.external.api_caller import APICaller
from app.services.external.tracking_service import ExternalAPIService
from app.services.knowledge.brain_service import BrainService
from app.services.knowledge.learning_service import LearningService
from app.services.media.docx_processor import DocxProcessor
from app.services.media.image_processor import ImageProcessor
from app.services.media.media_router import MediaRouter
from app.services.media.pdf_processor import PDFProcessor
from app.services.messaging.admin_guide import AdminGuideService
from app.services.messaging.admin_notifier import AdminNotifier
from app.services.messaging.message_builder import MessageBuilder
from app.services.messaging.send_guard import SendGuard
from app.services.session.session_service import SessionService
from app.telegram.client import build_client
from app.telegram.handlers.admin_reply_handler import register_admin_reply_handler
from app.telegram.handlers.group_handler import register_group_handlers
from app.telegram.handlers.media_handler import register_media_handler
from app.telegram.handlers.private_handler import register_private_handlers
from app.telegram.handlers.self_command_handler import register_self_command_handler
from app.telegram.middleware import ping_redis


async def run() -> None:
    configure_logging()
    settings = get_settings()
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    if not await ping_redis():
        logger.warning("Redis is not reachable on startup")

    client = build_client()

    # Build singletons
    send_guard = SendGuard(
        settings, client=client, admin_group_id=settings.ADMIN_GROUP_ID
    )
    embedding_service = build_embedding_service()
    context_resolver = build_context_resolver()
    language_detector = LanguageDetector()
    intent_classifier = IntentClassifier()
    session_service = SessionService()
    message_builder = MessageBuilder()

    media_router = MediaRouter(
        processors=[ImageProcessor(), PDFProcessor(), DocxProcessor()]
    )
    external_api_service = ExternalAPIService(api_caller=APICaller())

    admin_notifier = AdminNotifier(
        client=client,
        admin_group_id=settings.ADMIN_GROUP_ID,
        message_builder=message_builder,
        send_guard=send_guard,
    )

    brain_service = BrainService(
        language_detector=language_detector,
        intent_classifier=intent_classifier,
        embedding_service=embedding_service,
        session_service=session_service,
        message_builder=message_builder,
        admin_notifier=admin_notifier,
        external_api_service=external_api_service,
        media_router=media_router,
        context_resolver=context_resolver,
    )

    learning_service = LearningService(
        embedding_service=embedding_service,
        translator=build_translator(),
    )

    guide_service = AdminGuideService(
        client=client,
        admin_group_id=settings.ADMIN_GROUP_ID,
        max_per_min=settings.MAX_MESSAGES_PER_MINUTE,
    )

    # Register handlers
    register_private_handlers(client, brain_service, send_guard)
    register_media_handler(client, brain_service, send_guard)
    register_admin_reply_handler(client, learning_service, admin_notifier)
    register_group_handlers(client)
    register_self_command_handler(client, guide_service)

    async with client:
        logger.info("Userbot connected. Listening for messages.")

        # Send the operator guide to Saved Messages on first run per version.
        try:
            await guide_service.send_if_new()
        except Exception as e:
            logger.warning(f"admin guide send_if_new failed: {e}")

        stop_event = asyncio.Event()
        loop = asyncio.get_running_loop()

        def _request_stop(signame: str) -> None:
            logger.info(f"Received {signame}; shutting down userbot...")
            stop_event.set()

        # POSIX: install loop signal handlers. Windows: signal.signal fallback.
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, _request_stop, sig.name)
            except (NotImplementedError, RuntimeError):
                try:
                    signal.signal(sig, lambda s, f, name=sig.name: _request_stop(name))
                except Exception:
                    pass

        try:
            await stop_event.wait()
        except (KeyboardInterrupt, asyncio.CancelledError):
            logger.info("Shutting down...")


def main() -> None:
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
