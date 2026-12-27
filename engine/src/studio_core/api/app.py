"""FastAPI application factory — serves the engine API + static panel."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from studio_core import __version__
from studio_core.api.desk_api import router as desk_router
from studio_core.api.routes import router
from studio_core.config import get_settings
from studio_core.jobs import JobStore
from studio_core.library import ensure_shared_layout
from studio_core.logging import setup_logging

PANEL_DIST = Path(__file__).resolve().parents[4] / "panel" / "dist"


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging()
    ensure_shared_layout(settings)
    store = JobStore(settings)
    store.recover_interrupted(message="Application restarted")
    store.prune(settings.job_history_limit)

    app = FastAPI(
        title="studio-core",
        version=__version__,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.include_router(router, prefix="/api")

    app.include_router(desk_router, prefix="/api")
    app.mount("/api/desk/ui", StaticFiles(directory=Path(__file__).with_name("desk")), name="desk")

    if PANEL_DIST.is_dir():
        app.mount("/", StaticFiles(directory=str(PANEL_DIST), html=True), name="panel")

    return app
