from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.models.base import Base, TimestampMixin


class LinkedGroup(Base, TimestampMixin):
    __tablename__ = "linked_groups"

    group_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    group_title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    group_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_admin_group: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    learn_from_group: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
