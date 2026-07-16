"""Media handler — VIEW only. Downloads file, hands off to BrainService.process_media."""
from __future__ import annotations

import os
import tempfile
from contextlib import suppress

from pyrogram import Client
from pyrogram.types import Message

from app.core.logging import logger
from app.services.knowledge.brain_service import BrainService
from app.services.messaging.send_guard import SendGuard
from app.telegram.filters.is_media import private_media_filter

MAX_MEDIA_BYTES = 20 * 1024 * 1024  # 20 MB


def register_media_handler(
    app: Client, brain_service: BrainService, send_guard: SendGuard
) -> None:
    @app.on_message(private_media_filter())
    async def handle_private_media(client: Client, message: Message) -> None:
        user = message.from_user
        if user is None:
            return

        # Reject oversized files early
        size = _media_size(message)
        if size and size > MAX_MEDIA_BYTES:
            logger.info(f"Media too large user_id={user.id} size={size}")
            return

        tmp_dir = tempfile.mkdtemp(prefix="mc_media_")
        file_path: str | None = None
        try:
            file_path = await message.download(file_name=os.path.join(tmp_dir, ""))
            if not file_path:
                return
            response = await brain_service.process_media(
                user_id=user.id,
                file_path=file_path,
                username=user.username,
            )
            if response.should_send and response.text:
                await send_guard.reply(client, message, response.text)
        except Exception as e:
            logger.error(
                f"media_handler error user_id={getattr(user, 'id', None)}: {e}"
            )
        finally:
            if file_path:
                with suppress(Exception):
                    os.remove(file_path)
            with suppress(Exception):
                os.rmdir(tmp_dir)


def _media_size(message: Message) -> int | None:
    # Only photos/documents reach this handler (see private_media_filter).
    for attr in ("photo", "document"):
        m = getattr(message, attr, None)
        if m is not None:
            return getattr(m, "file_size", None)
    return None
