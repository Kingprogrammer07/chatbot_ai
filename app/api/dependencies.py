"""Common FastAPI dependencies + lazy-cached service singletons."""
from __future__ import annotations

from collections.abc import AsyncIterator
from functools import lru_cache

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.services.ai.embedding_service import build_embedding_service
from app.services.ai.interfaces.i_embedding_service import IEmbeddingService
from app.services.ai.interfaces.i_translator import ITranslator
from app.services.ai.translator import build_translator
from app.services.analytics_service import AnalyticsService
from app.services.knowledge.knowledge_admin_service import KnowledgeAdminService
from app.services.knowledge.pending_admin_service import PendingAdminService
from app.services.knowledge.template_service import TemplateService


async def db_dep() -> AsyncIterator[AsyncSession]:
    async for session in get_db():
        yield session


def settings_dep() -> Settings:
    return get_settings()


async def auth_dep(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(settings_dep),
) -> dict:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header",
        )
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Expected 'Bearer <token>'",
        )
    try:
        return decode_access_token(token)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        ) from e


# --- Service singletons ---

@lru_cache
def _embedding_service() -> IEmbeddingService:
    return build_embedding_service()


@lru_cache
def _translator() -> ITranslator:
    return build_translator()


def embedding_service_dep() -> IEmbeddingService:
    return _embedding_service()


def knowledge_admin_dep() -> KnowledgeAdminService:
    return KnowledgeAdminService(_embedding_service())


def pending_admin_dep() -> PendingAdminService:
    return PendingAdminService(_embedding_service(), _translator())


def template_dep() -> TemplateService:
    return TemplateService(_embedding_service())


def analytics_dep() -> AnalyticsService:
    return AnalyticsService()
