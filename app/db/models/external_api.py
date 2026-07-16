from __future__ import annotations

from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.models.base import Base, TimestampMixin


class ExternalAPIConfig(Base, TimestampMixin):
    __tablename__ = "external_api_configs"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    base_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    auth_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    # Fernet-encrypted at write time. Never log this column.
    auth_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    endpoint_template: Mapped[str | None] = mapped_column(String(500), nullable=True)
    trigger_keywords: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    response_mapping: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
