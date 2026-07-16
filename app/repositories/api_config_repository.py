from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt_value, encrypt_value
from app.db.models.external_api import ExternalAPIConfig
from app.repositories.interfaces.i_api_config_repository import IApiConfigRepository


def _to_dict(row: ExternalAPIConfig, *, include_secret: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": row.id,
        "name": row.name,
        "description": row.description,
        "base_url": row.base_url,
        "auth_type": row.auth_type,
        "endpoint_template": row.endpoint_template,
        "trigger_keywords": row.trigger_keywords or [],
        "response_mapping": row.response_mapping or {},
        "is_active": row.is_active,
        "timeout_seconds": row.timeout_seconds,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }
    if include_secret:
        out["auth_value"] = decrypt_value(row.auth_value) if row.auth_value else None
    return out


class APIConfigRepository(IApiConfigRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        if data.get("auth_value"):
            data = {**data, "auth_value": encrypt_value(data["auth_value"])}
        row = ExternalAPIConfig(**data)
        self.session.add(row)
        await self.session.flush()
        await self.session.refresh(row)
        return _to_dict(row)

    async def get(self, config_id: UUID, *, include_secret: bool = False) -> dict[str, Any] | None:
        row = (
            await self.session.execute(
                select(ExternalAPIConfig).where(ExternalAPIConfig.id == config_id)
            )
        ).scalar_one_or_none()
        return _to_dict(row, include_secret=include_secret) if row else None

    async def update(self, config_id: UUID, data: dict[str, Any]) -> dict[str, Any] | None:
        if "auth_value" in data and data["auth_value"]:
            data = {**data, "auth_value": encrypt_value(data["auth_value"])}
        if data:
            await self.session.execute(
                update(ExternalAPIConfig)
                .where(ExternalAPIConfig.id == config_id)
                .values(**data)
            )
            await self.session.flush()
        return await self.get(config_id)

    async def deactivate(self, config_id: UUID) -> bool:
        result = await self.session.execute(
            update(ExternalAPIConfig)
            .where(ExternalAPIConfig.id == config_id)
            .values(is_active=False)
        )
        await self.session.flush()
        return bool(result.rowcount)

    async def list_active(self) -> list[dict[str, Any]]:
        stmt = (
            select(ExternalAPIConfig)
            .where(ExternalAPIConfig.is_active.is_(True))
            .order_by(desc(ExternalAPIConfig.updated_at))
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return [_to_dict(r, include_secret=True) for r in rows]

    async def list(
        self, *, offset: int = 0, limit: int = 50
    ) -> tuple[list[dict[str, Any]], int]:
        stmt = (
            select(ExternalAPIConfig)
            .order_by(desc(ExternalAPIConfig.updated_at))
            .offset(offset)
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        total = (
            await self.session.execute(select(func.count(ExternalAPIConfig.id)))
        ).scalar_one()
        return [_to_dict(r) for r in rows], int(total)
