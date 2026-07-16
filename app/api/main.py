"""FastAPI app instance — full Phase 3 router set."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.middleware.cors_middleware import install_cors
from app.api.middleware.rate_limit import install_rate_limit
from app.api.routes import (
    analytics,
    auth,
    conversations,
    external_apis,
    groups,
    knowledge,
    pending,
    templates,
    users,
    ws,
)
from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.logging import configure_logging, logger


@asynccontextmanager
async def lifespan(app: FastAPI):  # noqa: ARG001
    configure_logging()
    settings = get_settings()
    logger.info(f"FastAPI starting — {settings.APP_NAME} v{settings.APP_VERSION}")
    yield
    logger.info("FastAPI shutting down")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    install_cors(app)
    install_rate_limit(app, max_per_minute=120)

    @app.exception_handler(AppException)
    async def app_exception_handler(_: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message or exc.code},
        )

    @app.get("/health", tags=["meta"])
    async def health() -> dict:
        return {"status": "ok", "name": settings.APP_NAME, "version": settings.APP_VERSION}

    @app.get("/", tags=["meta"])
    async def root() -> dict:
        return {"name": settings.APP_NAME, "docs": "/docs"}

    # Routers
    app.include_router(auth.router)
    app.include_router(knowledge.router)
    app.include_router(pending.router)
    app.include_router(conversations.router)
    app.include_router(users.router)
    app.include_router(groups.router)
    app.include_router(external_apis.router)
    app.include_router(templates.router)
    app.include_router(analytics.router)
    app.include_router(ws.router)

    # Static admin SPA
    static_dir = Path(__file__).parent / "static"
    if static_dir.is_dir():
        app.mount("/admin/static", StaticFiles(directory=str(static_dir)), name="admin-static")

        @app.get("/admin", include_in_schema=False)
        async def admin_index() -> FileResponse:
            return FileResponse(str(static_dir / "admin.html"))

        @app.get("/admin/", include_in_schema=False)
        async def admin_index_slash() -> RedirectResponse:
            return RedirectResponse(url="/admin")

    return app


app = create_app()
