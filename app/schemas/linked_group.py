from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class GroupCreate(BaseModel):
    group_id: int
    group_title: str | None = None
    group_username: str | None = None
    is_admin_group: bool = False
    learn_from_group: bool = False


class GroupUpdate(BaseModel):
    group_title: str | None = None
    group_username: str | None = None
    is_admin_group: bool | None = None
    learn_from_group: bool | None = None
    is_active: bool | None = None


class GroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    group_id: int
    group_title: str | None = None
    group_username: str | None = None
    is_admin_group: bool
    learn_from_group: bool
    is_active: bool
    added_at: datetime
