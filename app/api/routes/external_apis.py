"""External API config routes — admin manages tracking/pricing endpoints at runtime."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import auth_dep, db_dep
from app.repositories.api_config_repository import APIConfigRepository
from app.schemas.common import Page, StatusResponse
from app.schemas.external_api import (
    APIConfigCreate,
    APIConfigResponse,
    APIConfigUpdate,
)

router = APIRouter(prefix="/api/v1/external-apis", tags=["external-apis"])


@router.get("/", response_model=Page[APIConfigResponse])
async def list_configs(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> Page[APIConfigResponse]:
    items, total = await APIConfigRepository(session).list(
        offset=(page - 1) * size, limit=size
    )
    return Page(items=items, total=total, page=page, size=size)


@router.post("/", response_model=APIConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_config(
    payload: APIConfigCreate,
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> dict:
    data = payload.model_dump()
    data["base_url"] = str(data["base_url"])
    return await APIConfigRepository(session).create(data)


@router.get("/{config_id}", response_model=APIConfigResponse)
async def get_config(
    config_id: UUID,
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> dict:
    row = await APIConfigRepository(session).get(config_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    return row


@router.put("/{config_id}", response_model=APIConfigResponse)
@router.patch("/{config_id}", response_model=APIConfigResponse)
async def update_config(
    config_id: UUID,
    payload: APIConfigUpdate,
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> dict:
    data = payload.model_dump(exclude_unset=True)
    if "base_url" in data and data["base_url"] is not None:
        data["base_url"] = str(data["base_url"])
    row = await APIConfigRepository(session).update(config_id, data)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    return row


@router.delete("/{config_id}", response_model=StatusResponse)
async def delete_config(
    config_id: UUID,
    _: dict = Depends(auth_dep),
    session: AsyncSession = Depends(db_dep),
) -> StatusResponse:
    ok = await APIConfigRepository(session).deactivate(config_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return StatusResponse(status="ok", message="deactivated")
