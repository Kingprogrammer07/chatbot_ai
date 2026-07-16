"""Pyrogram client factory."""
from __future__ import annotations

from pathlib import Path

from pyrogram import Client

from app.core.config import get_settings


def build_client() -> Client:
    settings = get_settings()
    workdir = Path("sessions")
    workdir.mkdir(parents=True, exist_ok=True)
    return Client(
        name=settings.TELEGRAM_SESSION_NAME,
        api_id=settings.TELEGRAM_API_ID,
        api_hash=settings.TELEGRAM_API_HASH,
        phone_number=settings.TELEGRAM_PHONE_NUMBER,
        workdir=str(workdir),
        in_memory=False,
    )
