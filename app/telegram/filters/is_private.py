from __future__ import annotations

from pyrogram import filters


def private_text_filter():
    # Exclude `filters.me` so messages the userbot owner types in their own
    # Saved Messages (commands like /guide) don't get treated as user queries.
    return filters.private & filters.text & ~filters.bot & ~filters.me
