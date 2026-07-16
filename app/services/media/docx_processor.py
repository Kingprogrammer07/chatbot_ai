"""DOCX text extraction via python-docx. Reads paragraphs and table cells."""
from __future__ import annotations

import asyncio
from pathlib import Path

from app.core.exceptions import MediaProcessingError
from app.core.logging import logger
from app.services.media.interfaces.i_media_processor import (
    IMediaProcessor,
    MediaProcessResult,
)


class DocxProcessor(IMediaProcessor):
    SUPPORTED_MIMES = (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    )
    MAX_TEXT_LENGTH = 5000

    async def process(self, file_path: str) -> MediaProcessResult:
        if not Path(file_path).exists():
            return MediaProcessResult(
                success=False, media_type="docx", error=f"File not found: {file_path}"
            )
        try:
            text = await asyncio.to_thread(self._extract, file_path)
        except Exception as e:
            logger.error(f"DOCX extract failed for {file_path}: {e}")
            raise MediaProcessingError(f"DOCX extract failed: {e}") from e

        return MediaProcessResult(
            success=True,
            media_type="docx",
            text=text[: self.MAX_TEXT_LENGTH].strip(),
        )

    def _extract(self, file_path: str) -> str:
        from docx import Document

        doc = Document(file_path)
        parts: list[str] = []
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text)
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        return "\n".join(parts)
