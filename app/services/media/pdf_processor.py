"""PDF text extraction via pymupdf (fitz). Falls back to OCR for image-only pages."""
from __future__ import annotations

import asyncio
from pathlib import Path

from app.core.exceptions import MediaProcessingError
from app.core.logging import logger
from app.services.media.interfaces.i_media_processor import (
    IMediaProcessor,
    MediaProcessResult,
)


class PDFProcessor(IMediaProcessor):
    SUPPORTED_MIMES = ("application/pdf",)
    MAX_PAGES = 20
    MAX_TEXT_LENGTH = 5000
    OCR_LANG = "uzb+rus+eng"

    async def process(self, file_path: str) -> MediaProcessResult:
        if not Path(file_path).exists():
            return MediaProcessResult(
                success=False, media_type="pdf", error=f"File not found: {file_path}"
            )
        try:
            text, pages = await asyncio.to_thread(self._extract, file_path)
        except Exception as e:
            logger.error(f"PDF extract failed for {file_path}: {e}")
            raise MediaProcessingError(f"PDF extract failed: {e}") from e

        return MediaProcessResult(
            success=True,
            media_type="pdf",
            text=text[: self.MAX_TEXT_LENGTH].strip(),
            pages=pages,
        )

    def _extract(self, file_path: str) -> tuple[str, int]:
        import fitz  # pymupdf

        parts: list[str] = []
        with fitz.open(file_path) as doc:
            page_count = min(len(doc), self.MAX_PAGES)
            for i in range(page_count):
                page = doc[i]
                txt = page.get_text() or ""
                if txt.strip():
                    parts.append(txt)
                    continue
                # No text — try OCR on rasterized page
                try:
                    parts.append(self._ocr_page(page))
                except Exception as e:
                    logger.warning(f"OCR fallback failed page={i}: {e}")
        return "\n".join(parts), page_count

    def _ocr_page(self, page) -> str:
        import io

        import pytesseract
        from PIL import Image

        pix = page.get_pixmap(dpi=200)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        return pytesseract.image_to_string(img, lang=self.OCR_LANG) or ""
