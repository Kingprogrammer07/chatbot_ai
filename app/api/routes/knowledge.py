"""Knowledge base routes — thin views; logic in KnowledgeAdminService."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import auth_dep, knowledge_admin_dep
from app.schemas.common import IdResponse, Page, StatusResponse
from app.schemas.knowledge import (
    BulkKnowledgeCreate,
    KnowledgeCreate,
    KnowledgeResponse,
    KnowledgeSearchHit,
    KnowledgeSearchRequest,
    KnowledgeUpdate,
)
from app.services.knowledge.knowledge_admin_service import KnowledgeAdminService

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge"])


@router.get("/", response_model=Page[KnowledgeResponse])
async def list_knowledge(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    search: str | None = None,
    is_active: bool | None = True,
    _: dict = Depends(auth_dep),
    svc: KnowledgeAdminService = Depends(knowledge_admin_dep),
) -> Page[KnowledgeResponse]:
    items, total = await svc.list(
        offset=(page - 1) * size, limit=size, search=search, is_active=is_active
    )
    return Page(items=items, total=total, page=page, size=size)


@router.post("/", response_model=KnowledgeResponse, status_code=status.HTTP_201_CREATED)
async def create_knowledge(
    payload: KnowledgeCreate,
    auth: dict = Depends(auth_dep),
    svc: KnowledgeAdminService = Depends(knowledge_admin_dep),
) -> dict:
    return await svc.create(payload.model_dump(), created_by=auth.get("sub"))


@router.post("/bulk", response_model=dict)
async def bulk_create_knowledge(
    payload: BulkKnowledgeCreate,
    auth: dict = Depends(auth_dep),
    svc: KnowledgeAdminService = Depends(knowledge_admin_dep),
) -> dict:
    return await svc.bulk_create(
        [item.model_dump() for item in payload.items], created_by=auth.get("sub")
    )


@router.post("/search", response_model=list[KnowledgeSearchHit])
async def search_knowledge(
    payload: KnowledgeSearchRequest,
    _: dict = Depends(auth_dep),
    svc: KnowledgeAdminService = Depends(knowledge_admin_dep),
) -> list[dict]:
    return await svc.search(
        query=payload.query, threshold=payload.threshold, limit=payload.limit
    )


@router.get("/{knowledge_id}", response_model=KnowledgeResponse)
async def get_knowledge(
    knowledge_id: UUID,
    _: dict = Depends(auth_dep),
    svc: KnowledgeAdminService = Depends(knowledge_admin_dep),
) -> dict:
    row = await svc.get(knowledge_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    return row


@router.put("/{knowledge_id}", response_model=KnowledgeResponse)
@router.patch("/{knowledge_id}", response_model=KnowledgeResponse)
async def update_knowledge(
    knowledge_id: UUID,
    payload: KnowledgeUpdate,
    auth: dict = Depends(auth_dep),
    svc: KnowledgeAdminService = Depends(knowledge_admin_dep),
) -> dict:
    row = await svc.update(
        knowledge_id, payload.model_dump(exclude_unset=True), updated_by=auth.get("sub")
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    return row


@router.delete("/{knowledge_id}", response_model=StatusResponse)
async def delete_knowledge(
    knowledge_id: UUID,
    _: dict = Depends(auth_dep),
    svc: KnowledgeAdminService = Depends(knowledge_admin_dep),
) -> StatusResponse:
    ok = await svc.delete(knowledge_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return StatusResponse(status="ok", message="soft-deleted")


__all__ = ["router", "IdResponse"]
