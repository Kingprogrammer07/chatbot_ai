from __future__ import annotations

from pyrogram import filters

from app.core.config import get_settings


def admin_group_filter():
    return filters.chat(get_settings().ADMIN_GROUP_ID)
