"""Image OCR via pytesseract. Pillow preprocesses for better accuracy."""
from __future__ import annotations

import asyncio
from pathlib import Path

from app.core.exceptions import MediaProcessingError
from app.core.logging import logger
from app.services.media.interfaces.i_media_processor import (
    IMediaProcessor,
    MediaProcessResult,
)


class ImageProcessor(IMediaProcessor):
    SUPPORTED_MIMES = (
        "image/jpeg",
        "image/png",
        "image/jpg",
        "image/webp",
        "image/bmp",
        "image/tiff",
    )
    OCR_LANG = "uzb+rus+eng"
    MAX_TEXT_LENGTH = 5000

    async def process(self, file_path: str) -> MediaProcessResult:
        if not Path(file_path).exists():
            return MediaProcessResult(
                success=False, media_type="image", error=f"File not found: {file_path}"
            )
        try:
            text = await asyncio.to_thread(self._ocr, file_path)
        except Exception as e:
            logger.error(f"OCR failed for {file_path}: {e}")
            raise MediaProcessingError(f"OCR failed: {e}") from e

        return MediaProcessResult(
            success=True,
            media_type="image",
            text=text[: self.MAX_TEXT_LENGTH].strip(),
        )

    def _ocr(self, file_path: str) -> str:
        import pytesseract
        from PIL import Image, ImageEnhance, ImageFilter

        with Image.open(file_path) as img:
            img = img.convert("L")  # grayscale
            img = ImageEnhance.Contrast(img).enhance(1.5)
            img = img.filter(ImageFilter.SHARPEN)
            return pytesseract.image_to_string(img, lang=self.OCR_LANG) or ""
