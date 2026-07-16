"""DM handler — VIEW only. Hands message to BrainService, returns response."""
from __future__ import annotations

from pyrogram import Client
from pyrogram.types import Message

from app.core.logging import logger
from app.services.knowledge.brain_service import BrainService
from app.services.messaging.send_guard import SendGuard
from app.telegram.filters.is_private import private_text_filter


def register_private_handlers(
    app: Client, brain_service: BrainService, send_guard: SendGuard
) -> None:
    @app.on_message(private_text_filter())
    async def handle_private_text(client: Client, message: Message) -> None:
        try:
            user = message.from_user
            if user is None:
                return
            response = await brain_service.process_message(
                user_id=user.id,
                message=message.text or "",
                username=user.username,
            )
            if response.should_send and response.text:
                await send_guard.reply(client, message, response.text)
        except Exception as e:
            logger.error(
                f"private_handler error user_id={getattr(message.from_user, 'id', None)}: {e}"
            )
