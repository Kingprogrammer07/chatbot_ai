"""Analytics — overview, top-questions, unanswered."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import analytics_dep, auth_dep
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/overview")
async def overview(
    _: dict = Depends(auth_dep),
    svc: AnalyticsService = Depends(analytics_dep),
) -> dict[str, Any]:
    return await svc.overview()


@router.get("/top-questions")
async def top_questions(
    limit: int = Query(20, ge=1, le=200),
    _: dict = Depends(auth_dep),
    svc: AnalyticsService = Depends(analytics_dep),
) -> list[dict[str, Any]]:
    return await svc.top_questions(limit=limit)


@router.get("/unanswered")
async def unanswered(
    limit: int = Query(50, ge=1, le=500),
    _: dict = Depends(auth_dep),
    svc: AnalyticsService = Depends(analytics_dep),
) -> list[dict[str, Any]]:
    return await svc.unanswered(limit=limit)
