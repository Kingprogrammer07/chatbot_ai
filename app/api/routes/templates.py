"""Template import/export routes. CSV+JSON parse → service.import_rows."""
from __future__ import annotations

import csv
import io
import json
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile

from app.api.dependencies import auth_dep, template_dep
from app.core.database import db_session
from app.repositories.knowledge_repository import KnowledgeRepository
from app.schemas.template import (
    TemplateImportPayload,
    TemplateImportResponse,
    TemplateRow,
)
from app.services.knowledge.template_service import TemplateService

router = APIRouter(prefix="/api/v1/templates", tags=["templates"])

CSV_FIELDS = [
    "question_original",
    "question_uz",
    "question_uz_cyr",
    "question_ru",
    "question_en",
    "answer_uz",
    "answer_uz_cyr",
    "answer_ru",
    "answer_en",
    "category_slug",
]


def _parse_csv(text: str) -> list[TemplateRow]:
    reader = csv.DictReader(io.StringIO(text))
    rows: list[TemplateRow] = []
    for raw in reader:
        cleaned = {k: (raw.get(k) or None) for k in CSV_FIELDS}
        if not cleaned.get("question_original"):
            continue
        rows.append(TemplateRow(**cleaned))
    return rows


def _parse_json(text: str) -> list[TemplateRow]:
    data = json.loads(text)
    if isinstance(data, dict) and "rows" in data:
        data = data["rows"]
    if not isinstance(data, list):
        raise ValueError("JSON must be array or {rows: []}")
    return [TemplateRow(**item) for item in data]


@router.post("/import", response_model=TemplateImportResponse)
async def import_template_payload(
    payload: TemplateImportPayload,
    auth: dict = Depends(auth_dep),
    svc: TemplateService = Depends(template_dep),
) -> dict:
    by = payload.imported_by or auth.get("sub") or "admin"
    return await svc.import_rows(
        payload.rows, imported_by=by, filename="api_payload", fmt="json"
    )


@router.post("/import/file", response_model=TemplateImportResponse)
async def import_template_file(
    file: UploadFile = File(...),
    auth: dict = Depends(auth_dep),
    svc: TemplateService = Depends(template_dep),
) -> dict:
    raw = (await file.read()).decode("utf-8")
    name = (file.filename or "").lower()
    try:
        if name.endswith(".csv"):
            rows = _parse_csv(raw)
            fmt = "csv"
        elif name.endswith(".json"):
            rows = _parse_json(raw)
            fmt = "json"
        else:
            raise HTTPException(status_code=400, detail="Use .csv or .json")
    except (ValueError, json.JSONDecodeError) as e:
        raise HTTPException(status_code=400, detail=f"Parse error: {e}") from e

    return await svc.import_rows(
        rows,
        imported_by=auth.get("sub") or "admin",
        filename=file.filename or "upload",
        fmt=fmt,
    )


@router.get("/imports", response_model=list[TemplateImportResponse])
async def list_imports(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    _: dict = Depends(auth_dep),
    svc: TemplateService = Depends(template_dep),
) -> list[dict]:
    return await svc.list_imports(offset=(page - 1) * size, limit=size)


@router.get("/exports")
async def export_knowledge(
    _: dict = Depends(auth_dep),
    limit: int = Query(1000, ge=1, le=10000),
) -> dict[str, Any]:
    """Returns active KB rows in template-import-compatible JSON shape."""
    async with db_session() as session:
        items, total = await KnowledgeRepository(session).list(
            offset=0, limit=limit, is_active=True
        )
    rows = [
        {
            "question_original": r["question_original"],
            "question_uz": r.get("question_uz"),
            "question_uz_cyr": r.get("question_uz_cyr"),
            "question_ru": r.get("question_ru"),
            "question_en": r.get("question_en"),
            "answer_uz": r.get("answer_uz"),
            "answer_uz_cyr": r.get("answer_uz_cyr"),
            "answer_ru": r.get("answer_ru"),
            "answer_en": r.get("answer_en"),
        }
        for r in items
    ]
    return {"rows": rows, "total": total}
