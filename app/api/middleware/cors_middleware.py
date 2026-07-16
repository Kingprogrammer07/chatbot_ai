"""CORS factory. main.py calls install_cors(app)."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings


def install_cors(app: FastAPI) -> None:
    settings = get_settings()
    # Auth is a Bearer token in the Authorization header (no cookies), so
    # credentials are not needed — and `allow_credentials=True` with a wildcard
    # origin is an invalid/over-permissive combo browsers reject anyway.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list or ["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
