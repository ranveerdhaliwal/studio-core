"""Resolve external binaries (yt-dlp, ffmpeg, ffprobe).

Lookup order (mirrors video-app ``binPath.ts``):
  1. Env override (``YT_DLP_BIN``, ``FFMPEG_BIN``, ``FFPROBE_BIN``)
  2. Bundled binary at ``engine/.bin/<name>`` (from ``scripts/install_yt_dlp.py``)
  3. ``shutil.which`` on PATH
  4. Bare name (shell resolves at runtime)
"""

from __future__ import annotations

import os
import shutil
import stat
from functools import lru_cache
from pathlib import Path

BinName = str

_ENV_FOR: dict[str, str] = {
    "yt-dlp": "YT_DLP_BIN",
    "ffmpeg": "FFMPEG_BIN",
    "ffprobe": "FFPROBE_BIN",
}

# studio_core/ → engine/
_ENGINE_ROOT = Path(__file__).resolve().parents[2]
_BUNDLED_BIN_DIR = _ENGINE_ROOT / ".bin"


def _is_executable(path: Path) -> bool:
    try:
        return path.is_file() and os.access(path, os.X_OK)
    except OSError:
        return False


@lru_cache(maxsize=8)
def resolve_bin(name: BinName) -> str:
    """Return an absolute path or bare binary name for *name*."""
    env_key = _ENV_FOR.get(name, "")
    if env_key:
        override = os.environ.get(env_key, "").strip()
        if override:
            override_path = Path(override)
            if _is_executable(override_path):
                return str(override_path.resolve())

    if name == "yt-dlp":
        candidates = (
            [_BUNDLED_BIN_DIR / "yt-dlp.exe", _BUNDLED_BIN_DIR / "yt-dlp"]
            if os.name == "nt"
            else [_BUNDLED_BIN_DIR / "yt-dlp"]
        )
        for bundled in candidates:
            if _is_executable(bundled):
                return str(bundled.resolve())

    found = shutil.which(name)
    if found:
        return found

    return name


def bundled_bin_dir() -> Path:
    return _BUNDLED_BIN_DIR


def ensure_bundled_bin_executable() -> None:
    """Best-effort chmod for postinstall downloads on Unix."""
    if os.name == "nt":
        return
    ytdlp = _BUNDLED_BIN_DIR / "yt-dlp"
    if ytdlp.is_file():
        mode = ytdlp.stat().st_mode
        ytdlp.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
