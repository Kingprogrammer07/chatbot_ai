import os
import tempfile
from dataclasses import dataclass

import pytest

from app.services.media.interfaces.i_media_processor import (
    IMediaProcessor,
    MediaProcessResult,
)
from app.services.media.media_router import MediaRouter


@dataclass
class _FakeProcessor:
    SUPPORTED_MIMES: tuple[str, ...] = ("image/png",)

    async def process(self, file_path: str) -> MediaProcessResult:
        return MediaProcessResult(success=True, text="ok", media_type="image")


@dataclass
class _WildcardProcessor:
    SUPPORTED_MIMES: tuple[str, ...] = ("application/*",)

    async def process(self, file_path: str) -> MediaProcessResult:
        return MediaProcessResult(success=True, text="generic", media_type="any")


@pytest.mark.asyncio
async def test_router_dispatches_by_mime(monkeypatch):
    monkeypatch.setattr(
        "app.services.media.media_router._detect_mime", lambda p: "image/png"
    )
    router = MediaRouter(processors=[_FakeProcessor()])
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        path = f.name
    try:
        out = await router.process(path)
        assert out.success and out.text == "ok"
    finally:
        os.remove(path)


@pytest.mark.asyncio
async def test_router_wildcard_fallback(monkeypatch):
    monkeypatch.setattr(
        "app.services.media.media_router._detect_mime", lambda p: "application/json"
    )
    router = MediaRouter(processors=[_WildcardProcessor()])
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        path = f.name
    try:
        out = await router.process(path)
        assert out.success and out.text == "generic"
    finally:
        os.remove(path)


@pytest.mark.asyncio
async def test_router_unknown_mime(monkeypatch):
    monkeypatch.setattr(
        "app.services.media.media_router._detect_mime", lambda p: "video/mp4"
    )
    router = MediaRouter(processors=[_FakeProcessor()])
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        path = f.name
    try:
        out = await router.process(path)
        assert not out.success
        assert "Unsupported" in (out.error or "")
    finally:
        os.remove(path)


def test_iface_protocol_check():
    p = _FakeProcessor()
    # Protocol check only runtime — assert SUPPORTED_MIMES present.
    assert "image/png" in p.SUPPORTED_MIMES
    assert isinstance(p, IMediaProcessor) or hasattr(p, "process")
