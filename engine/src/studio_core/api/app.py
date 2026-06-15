"""FastAPI application factory — serves the engine API + static panel."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from studio_core import __version__
from studio_core.api.routes import router
from studio_core.library import ensure_shared_layout
from studio_core.logging import setup_logging

PANEL_DIST = Path(__file__).resolve().parents[4] / "panel" / "dist"


def create_app() -> FastAPI:
    setup_logging()
    ensure_shared_layout()

    app = FastAPI(
        title="studio-core",
        version=__version__,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.include_router(router, prefix="/api")

    if PANEL_DIST.is_dir():
        app.mount("/", StaticFiles(directory=str(PANEL_DIST), html=True), name="panel")

    return app
