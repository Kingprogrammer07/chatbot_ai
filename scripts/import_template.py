"""CLI: import a CSV/JSON template file into the knowledge base.

Usage:
  poetry run python -m scripts.import_template path/to/file.csv [--by alice]
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import io
import json
import sys
from pathlib import Path

from app.core.logging import configure_logging, logger
from app.schemas.template import TemplateRow
from app.services.ai.embedding_service import build_embedding_service
from app.services.knowledge.template_service import TemplateService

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


async def run(path: Path, imported_by: str) -> int:
    configure_logging()
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".csv":
        rows = _parse_csv(text)
        fmt = "csv"
    elif path.suffix.lower() == ".json":
        rows = _parse_json(text)
        fmt = "json"
    else:
        logger.error(f"Unsupported extension: {path.suffix}")
        return 2

    svc = TemplateService(build_embedding_service())
    summary = await svc.import_rows(
        rows, imported_by=imported_by, filename=path.name, fmt=fmt
    )
    logger.info(
        f"Done. total={summary['rows_total']} "
        f"imported={summary['rows_imported']} skipped={summary['rows_skipped']} "
        f"status={summary['status']}"
    )
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Path to .csv or .json template file")
    parser.add_argument("--by", default="cli", help="imported_by username")
    args = parser.parse_args()

    p = Path(args.path)
    if not p.exists():
        print(f"File not found: {p}", file=sys.stderr)
        sys.exit(1)
    sys.exit(asyncio.run(run(p, args.by)))


if __name__ == "__main__":
    main()
