"""Linked group routes — list/add/update/deactivate."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import auth_dep, db_dep
from app.repositories.group_repository import GroupRepository
from app.schemas.common import Page, StatusResponse
from app.schemas.linked_group import GroupCreate, GroupResponse, GroupUpdate

router = APIRouter(prefix="/api/v1/groups", tags=["groups"])


@router.get("/", response_model=Page[GroupResponse])
async def list_groups(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> Page[GroupResponse]:
    items, total = await GroupRepository(session).list(
        offset=(page - 1) * size, limit=size
    )
    return Page(items=items, total=total, page=page, size=size)


@router.post("/", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
async def create_group(
    payload: GroupCreate,
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> dict:
    return await GroupRepository(session).create(payload.model_dump())


@router.patch("/{group_pk}", response_model=GroupResponse)
async def update_group(
    group_pk: UUID,
    payload: GroupUpdate,
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> dict:
    row = await GroupRepository(session).update(
        group_pk, payload.model_dump(exclude_unset=True)
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    return row


@router.delete("/{group_pk}", response_model=StatusResponse)
async def delete_group(
    group_pk: UUID,
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> StatusResponse:
    ok = await GroupRepository(session).deactivate(group_pk)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return StatusResponse(status="ok", message="deactivated")
