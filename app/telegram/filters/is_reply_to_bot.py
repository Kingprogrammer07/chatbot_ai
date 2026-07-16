from __future__ import annotations

from pyrogram import filters
from pyrogram.types import Message


async def _is_reply_to_self(_, client, message: Message) -> bool:
    if not message.reply_to_message:
        return False
    me = await client.get_me()
    sender = message.reply_to_message.from_user
    return bool(sender) and sender.id == me.id


reply_to_bot_filter = filters.create(_is_reply_to_self)
