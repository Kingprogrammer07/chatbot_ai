"""Sends 'unknown question' notifications to the admin group via Pyrogram."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from app.core.logging import logger
from app.services.ai.language import Language
from app.services.messaging.message_builder import MessageBuilder
from app.services.messaging.response_templates import TemplateKey

if TYPE_CHECKING:
    from pyrogram import Client


class AdminNotifier:
    def __init__(
        self,
        client: "Client",
        admin_group_id: int,
        message_builder: MessageBuilder,
        notify_language: Language = Language.UZBEK_LATIN,
    ) -> None:
        self.client = client
        self.admin_group_id = admin_group_id
        self.message_builder = message_builder
        self.notify_language = notify_language

    async def notify_unknown(
        self,
        *,
        question: str,
        user_id: int,
        username: str | None,
        user_language: Language,
    ) -> int | None:
        """Returns the admin-group message id (used as the learn key) or None on failure."""
        text = self.message_builder.from_template(
            TemplateKey.ADMIN_NEW_QUESTION,
            self.notify_language,
            username=username or "—",
            user_id=user_id,
            language=user_language.value,
            time=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            question=question,
        )
        try:
            msg = await self.client.send_message(
                chat_id=self.admin_group_id,
                text=text,
            )
            return getattr(msg, "id", None) or getattr(msg, "message_id", None)
        except Exception as e:
            logger.error(f"Admin notify failed: {e}")
            return None

    async def acknowledge_learned(self, reply_to_message_id: int) -> None:
        text = self.message_builder.from_template(
            TemplateKey.ADMIN_LEARNED_ACK, self.notify_language
        )
        try:
            await self.client.send_message(
                chat_id=self.admin_group_id,
                text=text,
                reply_to_message_id=reply_to_message_id,
            )
        except Exception as e:
            logger.error(f"Admin ack failed: {e}")

    async def acknowledge_failure(self, reply_to_message_id: int) -> None:
        text = self.message_builder.from_template(
            TemplateKey.LEARN_FAILED, self.notify_language
        )
        try:
            await self.client.send_message(
                chat_id=self.admin_group_id,
                text=text,
                reply_to_message_id=reply_to_message_id,
            )
        except Exception as e:
            logger.error(f"Admin fail-ack failed: {e}")
