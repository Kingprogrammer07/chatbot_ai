"""Telegram user routes — list, get by telegram_id, update flags."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import auth_dep, db_dep
from app.repositories.user_repository import UserRepository
from app.schemas.common import Page
from app.schemas.user import UserResponse, UserUpdate

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/", response_model=Page[UserResponse])
async def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> Page[UserResponse]:
    items, total = await UserRepository(session).list(
        offset=(page - 1) * size, limit=size
    )
    return Page(items=items, total=total, page=page, size=size)


@router.get("/{telegram_id}", response_model=UserResponse)
async def get_user(
    telegram_id: int,
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> dict:
    row = await UserRepository(session).get_by_telegram_id(telegram_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    return row


@router.patch("/{telegram_id}", response_model=UserResponse)
async def update_user(
    telegram_id: int,
    payload: UserUpdate,
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> dict:
    repo = UserRepository(session)
    if payload.preferred_language is not None:
        await repo.update_language(telegram_id, payload.preferred_language)
    if payload.is_blocked is not None:
        # Block/unblock — direct update via raw SQL helper
        from sqlalchemy import update

        from app.db.models.user import TelegramUser

        await session.execute(
            update(TelegramUser)
            .where(TelegramUser.telegram_id == telegram_id)
            .values(is_blocked=payload.is_blocked)
        )
        await session.flush()
    row = await repo.get_by_telegram_id(telegram_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    return row
