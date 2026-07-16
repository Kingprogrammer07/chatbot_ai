from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TemplateRow(BaseModel):
    question_original: str
    question_uz: str | None = None
    question_uz_cyr: str | None = None
    question_ru: str | None = None
    question_en: str | None = None
    answer_uz: str | None = None
    answer_uz_cyr: str | None = None
    answer_ru: str | None = None
    answer_en: str | None = None
    category_slug: str | None = None


class TemplateImportPayload(BaseModel):
    rows: list[TemplateRow]
    imported_by: str | None = None


class TemplateImportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    format: str
    rows_total: int
    rows_imported: int
    rows_skipped: int
    status: str
    error_message: str | None = None
    started_at: datetime
    finished_at: datetime | None = None
