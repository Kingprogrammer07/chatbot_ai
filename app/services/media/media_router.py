"""MIME-based router. Detects file type with python-magic, dispatches to processor."""
from __future__ import annotations

import mimetypes
from pathlib import Path

from app.core.logging import logger
from app.services.media.interfaces.i_media_processor import (
    IMediaProcessor,
    MediaProcessResult,
)


def _detect_mime(file_path: str) -> str:
    try:
        import magic  # python-magic

        return magic.from_file(file_path, mime=True) or ""
    except Exception as e:
        logger.warning(f"libmagic unavailable, falling back to mimetypes: {e}")
        guess, _ = mimetypes.guess_type(file_path)
        return guess or ""


class MediaRouter:
    """Holds {mime: processor} map. Add new media types via register()."""

    def __init__(self, processors: list[IMediaProcessor] | None = None) -> None:
        self._by_mime: dict[str, IMediaProcessor] = {}
        if processors:
            for p in processors:
                self.register(p)

    def register(self, processor: IMediaProcessor) -> None:
        for mime in getattr(processor, "SUPPORTED_MIMES", ()):
            self._by_mime[mime] = processor
            # Also index a type/* wildcard (first processor wins) so an unknown
            # subtype like image/heic still routes to a plausible processor.
            if "/" in mime:
                self._by_mime.setdefault(mime.split("/", 1)[0] + "/*", processor)

    async def process(self, file_path: str) -> MediaProcessResult:
        if not Path(file_path).exists():
            return MediaProcessResult(
                success=False, error=f"File not found: {file_path}"
            )

        mime = _detect_mime(file_path)
        processor = self._find(mime)
        if processor is None:
            return MediaProcessResult(
                success=False, error=f"Unsupported file type: {mime or 'unknown'}"
            )
        return await processor.process(file_path)

    def _find(self, mime: str) -> IMediaProcessor | None:
        if not mime:
            return None
        if mime in self._by_mime:
            return self._by_mime[mime]
        # Wildcard match — e.g. image/* covers image/heic
        prefix = mime.split("/", 1)[0] + "/*"
        return self._by_mime.get(prefix)
