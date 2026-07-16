from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    name_uz: str = Field(..., min_length=1)
    name_ru: str = Field(..., min_length=1)
    name_en: str = Field(..., min_length=1)
    slug: str = Field(..., min_length=1, max_length=100)
    description: str | None = None


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name_uz: str
    name_ru: str
    name_en: str
    slug: str
    description: str | None = None
    is_active: bool
    created_at: datetime
