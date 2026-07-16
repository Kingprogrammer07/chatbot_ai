from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PendingQuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    original_user_id: int
    original_username: str | None = None
    original_message: str
    original_language: str
    admin_group_id: int
    admin_message_id: int
    admin_answer: str | None = None
    answered_by: str | None = None
    answered_at: datetime | None = None
    status: str
    knowledge_id: UUID | None = None
    created_at: datetime
    expires_at: datetime


class AnswerPayload(BaseModel):
    answer: str = Field(..., min_length=1)
    # Optional: the route falls back to the JWT subject when omitted, so the
    # admin panel doesn't have to send it.
    answered_by: str | None = Field(default=None, min_length=1)
