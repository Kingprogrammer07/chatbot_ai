from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None = None
    telegram_user_id: int
    message_text: str | None = None
    direction: str
    language: str | None = None
    knowledge_id: UUID | None = None
    media_type: str | None = None
    intent: str | None = None
    response_time_ms: int | None = None
    created_at: datetime
