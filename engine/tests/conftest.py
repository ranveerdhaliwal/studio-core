"""Shared fixtures for tests."""

from pathlib import Path

import pytest

from studio_core.config import get_settings


@pytest.fixture(autouse=True)
def _isolated_shared_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Every test gets its own temporary shared root."""
    monkeypatch.setenv("STUDIO_SHARED_ROOT", str(tmp_path / "shared"))
    monkeypatch.setenv("COMFYUI_BASE_URL", "http://localhost:19999")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
