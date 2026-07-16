"""Interface for media processors. Subclass + register in MediaRouter."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass
class MediaProcessResult:
    success: bool
    text: str = ""
    media_type: str = ""
    error: str | None = None
    pages: int | None = None


@runtime_checkable
class IMediaProcessor(Protocol):
    """All processors implement async process(file_path) -> MediaProcessResult."""

    SUPPORTED_MIMES: tuple[str, ...]

    async def process(self, file_path: str) -> MediaProcessResult: ...
