"""Slash commands typed by the userbot owner in their own Saved Messages.

Userbot specifics: messages sent by the account itself land here with
`message.from_user.is_self == True`. We match `filters.me` to scope the handler
to outgoing messages, then check the chat is the user's own (Saved Messages =
private chat with self).
"""
from __future__ import annotations

from pyrogram import Client, filters
from pyrogram.types import Message

from app.core.logging import logger
from app.services.messaging.admin_guide import AdminGuideService


def register_self_command_handler(
    app: Client, guide_service: AdminGuideService
) -> None:
    @app.on_message(filters.me & filters.private & filters.text)
    async def handle_self_command(client: Client, message: Message) -> None:
        text = (message.text or "").strip()
        if not text.startswith("/"):
            return
        # Only act on Saved Messages chat (peer == self)
        if message.chat is None or message.chat.id != message.from_user.id:
            return

        cmd = text.split()[0].lower()
        try:
            if cmd in ("/guide", "/help"):
                await guide_service.force_resend()
            elif cmd == "/status":
                await _send_status(client, message)
        except Exception as e:
            logger.error(f"self command {cmd!r} failed: {e}")


async def _send_status(client: Client, message: Message) -> None:
    """Quick health snapshot. Pulls live counts from DB + Redis."""
    from sqlalchemy import func, select

    from app.core.database import db_session
    from app.core.redis_client import Keys, get_redis
    from app.db.models.knowledge import KnowledgeBase
    from app.db.models.pending_question import PendingQuestion

    redis = get_redis()
    try:
        bot_status = await redis.get(Keys.BOT_STATUS)
    except Exception:
        bot_status = None

    kb_count: int | str = "?"
    pending_count: int | str = "?"
    try:
        async with db_session() as session:
            kb_count = (
                await session.execute(
                    select(func.count(KnowledgeBase.id)).where(
                        KnowledgeBase.is_active.is_(True)
                    )
                )
            ).scalar_one()
            pending_count = (
                await session.execute(
                    select(func.count(PendingQuestion.id)).where(
                        PendingQuestion.status == "waiting"
                    )
                )
            ).scalar_one()
    except Exception as e:
        logger.warning(f"/status DB lookup failed: {e}")

    text = (
        "📊 **Bot status**\n\n"
        f"• Heartbeat: `{bot_status or 'no signal'}`\n"
        f"• KB rows (active): `{kb_count}`\n"
        f"• Pending (waiting): `{pending_count}`\n"
    )
    try:
        from pyrogram import enums

        await message.reply_text(text, parse_mode=enums.ParseMode.MARKDOWN)
    except Exception as e:
        logger.warning(f"/status reply failed: {e}")
