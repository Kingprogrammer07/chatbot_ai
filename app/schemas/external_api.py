from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class APIConfigCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    base_url: HttpUrl
    auth_type: Literal["bearer", "api_key", "basic", "none"] = "none"
    auth_value: str | None = None
    endpoint_template: str | None = None
    trigger_keywords: list[str] = Field(default_factory=list)
    response_mapping: dict = Field(default_factory=dict)
    timeout_seconds: int = Field(default=10, ge=1, le=120)


class APIConfigUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    base_url: HttpUrl | None = None
    auth_type: Literal["bearer", "api_key", "basic", "none"] | None = None
    auth_value: str | None = None
    endpoint_template: str | None = None
    trigger_keywords: list[str] | None = None
    response_mapping: dict | None = None
    is_active: bool | None = None
    timeout_seconds: int | None = None


class APIConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None = None
    base_url: str
    auth_type: str | None = None
    # auth_value never returned in API responses (encrypted secret)
    endpoint_template: str | None = None
    trigger_keywords: list[str]
    response_mapping: dict
    is_active: bool
    timeout_seconds: int
    created_at: datetime
    updated_at: datetime
