from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeBaseFields(BaseModel):
    question_uz: str | None = None
    question_uz_cyr: str | None = None
    question_ru: str | None = None
    question_en: str | None = None
    answer_uz: str | None = None
    answer_uz_cyr: str | None = None
    answer_ru: str | None = None
    answer_en: str | None = None
    category_id: UUID | None = None
    source: str = "manual"
    confidence_score: float = 1.0


class KnowledgeCreate(KnowledgeBaseFields):
    question_original: str = Field(..., min_length=1)


class KnowledgeUpdate(KnowledgeBaseFields):
    question_original: str | None = None
    is_active: bool | None = None


class KnowledgeResponse(KnowledgeBaseFields):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    question_original: str
    use_count: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    created_by: str | None = None
    updated_by: str | None = None


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    threshold: float = Field(default=0.82, ge=0.0, le=1.0)
    limit: int = Field(default=5, ge=1, le=50)


class KnowledgeSearchHit(BaseModel):
    id: UUID
    question_original: str
    answer_uz: str | None = None
    answer_uz_cyr: str | None = None
    answer_ru: str | None = None
    answer_en: str | None = None
    similarity: float
    use_count: int


class BulkKnowledgeCreate(BaseModel):
    items: list[KnowledgeCreate]
