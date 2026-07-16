"""Template import service. Reads parsed rows, embeds, inserts KB rows, records import."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import desc, select

from app.core.database import db_session
from app.core.logging import logger
from app.db.models.template_import import TemplateImport
from app.repositories.knowledge_repository import KnowledgeRepository
from app.schemas.template import TemplateRow

if TYPE_CHECKING:
    from app.services.ai.interfaces.i_embedding_service import IEmbeddingService


def _row_to_dict(r: TemplateImport) -> dict[str, Any]:
    return {
        "id": r.id,
        "filename": r.filename,
        "format": r.format,
        "rows_total": r.rows_total,
        "rows_imported": r.rows_imported,
        "rows_skipped": r.rows_skipped,
        "status": r.status,
        "error_message": r.error_message,
        "imported_by": r.imported_by,
        "started_at": r.started_at,
        "finished_at": r.finished_at,
        "created_at": r.created_at,
        "updated_at": r.updated_at,
    }


class TemplateService:
    def __init__(self, embedding_service: "IEmbeddingService") -> None:
        self.embedding_service = embedding_service

    async def import_rows(
        self,
        rows: list[TemplateRow],
        *,
        imported_by: str | None = None,
        filename: str = "api_payload",
        fmt: str = "json",
    ) -> dict[str, Any]:
        """Inserts KB rows + records a template_imports row. Returns the import summary."""
        async with db_session() as session:
            import_row = TemplateImport(
                filename=filename,
                format=fmt,
                rows_total=len(rows),
                status="running",
                imported_by=imported_by,
            )
            session.add(import_row)
            await session.flush()
            await session.refresh(import_row)
            import_id: UUID = import_row.id

        imported = 0
        skipped = 0
        last_error: str | None = None

        for row in rows:
            if not row.question_original.strip():
                skipped += 1
                continue
            try:
                embedding = await self.embedding_service.embed(row.question_original)
            except Exception as e:
                logger.error(f"Template row embed failed: {e}")
                skipped += 1
                last_error = str(e)
                continue
            payload = row.model_dump(exclude={"category_slug"})
            payload["question_embedding"] = embedding
            payload["source"] = "template_import"
            if imported_by:
                payload["created_by"] = imported_by
                payload["updated_by"] = imported_by
            try:
                async with db_session() as session:
                    await KnowledgeRepository(session).create(payload)
                imported += 1
            except Exception as e:
                logger.error(f"Template row insert failed: {e}")
                skipped += 1
                last_error = str(e)

        async with db_session() as session:
            existing = (
                await session.execute(
                    select(TemplateImport).where(TemplateImport.id == import_id)
                )
            ).scalar_one()
            existing.rows_imported = imported
            existing.rows_skipped = skipped
            existing.status = "completed" if last_error is None else "completed_with_errors"
            existing.error_message = last_error
            existing.finished_at = datetime.now(timezone.utc)
            await session.flush()
            await session.refresh(existing)
            return _row_to_dict(existing)

    async def list_imports(
        self, *, offset: int = 0, limit: int = 50
    ) -> list[dict[str, Any]]:
        async with db_session() as session:
            rows = (
                await session.execute(
                    select(TemplateImport)
                    .order_by(desc(TemplateImport.started_at))
                    .offset(offset)
                    .limit(limit)
                )
            ).scalars().all()
            return [_row_to_dict(r) for r in rows]
