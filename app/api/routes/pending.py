"""Pending question routes — list, get, answer (creates KB row), cancel."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import auth_dep, pending_admin_dep
from app.schemas.common import IdResponse, Page, StatusResponse
from app.schemas.pending_question import AnswerPayload, PendingQuestionResponse
from app.services.knowledge.pending_admin_service import PendingAdminService

router = APIRouter(prefix="/api/v1/pending", tags=["pending"])


@router.get("/", response_model=Page[PendingQuestionResponse])
async def list_pending(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    status_filter: str | None = Query(None, alias="status"),
    _: dict = Depends(auth_dep),
    svc: PendingAdminService = Depends(pending_admin_dep),
) -> Page[PendingQuestionResponse]:
    items, total = await svc.list(
        status=status_filter, offset=(page - 1) * size, limit=size
    )
    return Page(items=items, total=total, page=page, size=size)


@router.get("/{pending_id}", response_model=PendingQuestionResponse)
async def get_pending(
    pending_id: UUID,
    _: dict = Depends(auth_dep),
    svc: PendingAdminService = Depends(pending_admin_dep),
) -> dict:
    row = await svc.get(pending_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    return row


@router.post(
    "/{pending_id}/answer",
    response_model=IdResponse,
    status_code=status.HTTP_201_CREATED,
)
async def answer_pending(
    pending_id: UUID,
    payload: AnswerPayload,
    auth: dict = Depends(auth_dep),
    svc: PendingAdminService = Depends(pending_admin_dep),
) -> IdResponse:
    answered_by = payload.answered_by or auth.get("sub") or "admin"
    knowledge_id = await svc.answer(
        pending_id, answer=payload.answer, answered_by=answered_by
    )
    if knowledge_id is None:
        raise HTTPException(status_code=400, detail="Cannot answer (not waiting / embed failed)")
    return IdResponse(id=str(knowledge_id))


@router.delete("/{pending_id}", response_model=StatusResponse)
async def cancel_pending(
    pending_id: UUID,
    _: dict = Depends(auth_dep),
    svc: PendingAdminService = Depends(pending_admin_dep),
) -> StatusResponse:
    ok = await svc.cancel(pending_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return StatusResponse(status="ok", message="cancelled")
