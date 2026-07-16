"""Sends 'unknown question' notifications to the admin group via Pyrogram."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from app.services.ai.language import Language
from app.services.messaging.message_builder import MessageBuilder
from app.services.messaging.response_templates import TemplateKey
from app.services.messaging.send_guard import SendGuard

if TYPE_CHECKING:
    from pyrogram import Client


class AdminNotifier:
    def __init__(
        self,
        client: "Client",
        admin_group_id: int,
        message_builder: MessageBuilder,
        send_guard: SendGuard,
        notify_language: Language = Language.UZBEK_LATIN,
    ) -> None:
        self.client = client
        self.admin_group_id = admin_group_id
        self.message_builder = message_builder
        self.send_guard = send_guard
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
        msg = await self.send_guard.send_message(
            self.client, self.admin_group_id, text
        )
        if msg is None:
            return None
        return getattr(msg, "id", None) or getattr(msg, "message_id", None)

    async def acknowledge_learned(self, reply_to_message_id: int) -> None:
        text = self.message_builder.from_template(
            TemplateKey.ADMIN_LEARNED_ACK, self.notify_language
        )
        await self.send_guard.send_message(
            self.client,
            self.admin_group_id,
            text,
            reply_to_message_id=reply_to_message_id,
        )

    async def acknowledge_failure(self, reply_to_message_id: int) -> None:
        text = self.message_builder.from_template(
            TemplateKey.LEARN_FAILED, self.notify_language
        )
        await self.send_guard.send_message(
            self.client,
            self.admin_group_id,
            text,
            reply_to_message_id=reply_to_message_id,
        )
