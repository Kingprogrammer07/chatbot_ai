from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class StatusResponse(BaseModel):
    status: str = "ok"
    message: str | None = None


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: dict | None = None


class Pagination(BaseModel):
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=200)


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    size: int


class IdResponse(BaseModel):
    id: str
