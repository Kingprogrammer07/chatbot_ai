"""Conversation logs — read-only routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import auth_dep, db_dep
from app.repositories.conversation_repository import ConversationRepository
from app.schemas.common import Page
from app.schemas.conversation import ConversationResponse

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])


@router.get("/user/{telegram_user_id}", response_model=Page[ConversationResponse])
async def list_user_conversations(
    telegram_user_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> Page[ConversationResponse]:
    items, total = await ConversationRepository(session).list_for_user(
        telegram_user_id, offset=(page - 1) * size, limit=size
    )
    return Page(items=items, total=total, page=page, size=size)
