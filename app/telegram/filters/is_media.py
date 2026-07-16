from __future__ import annotations

from pyrogram import filters


def private_media_filter():
    """Photos, documents, voice/audio not included (text-only intent for now)."""
    return (
        filters.private
        & ~filters.bot
        & (filters.photo | filters.document)
    )
