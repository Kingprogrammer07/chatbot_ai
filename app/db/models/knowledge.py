from __future__ import annotations

import uuid

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import get_settings
from app.db.models.base import Base, TimestampMixin

_settings = get_settings()


class KnowledgeBase(Base, TimestampMixin):
    __tablename__ = "knowledge_base"

    # Question (4 language variants)
    question_original: Mapped[str] = mapped_column(Text, nullable=False)
    question_uz: Mapped[str | None] = mapped_column(Text, nullable=True)
    question_uz_cyr: Mapped[str | None] = mapped_column(Text, nullable=True)
    question_ru: Mapped[str | None] = mapped_column(Text, nullable=True)
    question_en: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Answer (4 language variants)
    answer_uz: Mapped[str | None] = mapped_column(Text, nullable=True)
    answer_uz_cyr: Mapped[str | None] = mapped_column(Text, nullable=True)
    answer_ru: Mapped[str | None] = mapped_column(Text, nullable=True)
    answer_en: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Vector
    question_embedding: Mapped[list[float] | None] = mapped_column(
        Vector(_settings.EMBEDDING_DIMENSION), nullable=True
    )

    # Metadata
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )
    source: Mapped[str] = mapped_column(String(50), nullable=False, default="manual")
    confidence_score: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    use_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    # Audit
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    updated_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
