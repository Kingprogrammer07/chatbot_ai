"""Admin reply in admin group → LearningService → KB row."""
from __future__ import annotations

from pyrogram import Client, filters
from pyrogram.types import Message

from app.core.config import get_settings
from app.core.logging import logger
from app.services.knowledge.learning_service import LearningService
from app.services.messaging.admin_notifier import AdminNotifier


def register_admin_reply_handler(
    app: Client,
    learning_service: LearningService,
    admin_notifier: AdminNotifier,
) -> None:
    settings = get_settings()

    @app.on_message(
        filters.chat(settings.ADMIN_GROUP_ID) & filters.reply & filters.text
    )
    async def handle_admin_reply(client: Client, message: Message) -> None:
        try:
            replied = message.reply_to_message
            if replied is None:
                return
            me = await client.get_me()
            replied_sender = replied.from_user
            if not replied_sender or replied_sender.id != me.id:
                return

            admin = message.from_user
            admin_username = (
                (admin.username if admin and admin.username else None)
                or (f"id:{admin.id}" if admin else "unknown")
            )

            knowledge_id = await learning_service.learn_from_admin_reply(
                admin_message_id=replied.id,
                admin_reply_text=message.text or "",
                admin_username=admin_username,
            )
            if knowledge_id is None:
                await admin_notifier.acknowledge_failure(message.id)
            else:
                await admin_notifier.acknowledge_learned(message.id)
        except Exception as e:
            logger.error(f"admin_reply_handler error: {e}")
