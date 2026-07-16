from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    telegram_id: int
    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    preferred_language: str | None = None
    is_introduced: bool
    message_count: int
    last_seen: datetime | None = None
    is_blocked: bool
    created_at: datetime


class UserUpdate(BaseModel):
    preferred_language: str | None = None
    is_blocked: bool | None = None
