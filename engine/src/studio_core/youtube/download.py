"""Download full-track audio from YouTube via yt-dlp → MP3.

Patterns ported from video-app ``ytdlp.service.ts`` (cookie args, player clients).
For studio-core we extract audio only — ingest normalizes to WAV afterward.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from studio_core.binpath import ensure_bundled_bin_executable, resolve_bin
from studio_core.config import Settings, get_settings
from studio_core.library import ensure_shared_layout
from studio_core.logging import get_logger

logger = get_logger("youtube.download")

# YouTube extractor clients — same order as video-app b-roll downloads.
YT_PLAYER_CLIENTS = "android,tv,mweb,web_safari"

# Match existing reference-track naming: ``Title [videoId].mp3``
OUTPUT_TEMPLATE = "%(title)s [%(id)s].%(ext)s"

_VIDEO_ID_RE = re.compile(
    r"(?:youtu\.be/|v=|/embed/|/shorts/)([0-9A-Za-z_-]{11})"
)


def extract_youtube_video_id(url: str) -> str | None:
    """Best-effort video ID parse without calling yt-dlp."""
    match = _VIDEO_ID_RE.search(url.strip())
    return match.group(1) if match else None


def get_youtube_video_id(url: str, *, timeout: int = 60) -> str:
    """Resolve canonical 11-char video id via yt-dlp metadata."""
    vid = extract_youtube_video_id(url)
    if vid:
        return vid

    ensure_bundled_bin_executable()
    ytdlp = resolve_bin("yt-dlp")
    proc = subprocess.run(
        [ytdlp, "--print", "id", "--skip-download", "--no-warnings", url],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip()[-500:]
        raise RuntimeError(f"yt-dlp could not resolve video id: {tail}")

    resolved = proc.stdout.strip().splitlines()[-1].strip()
    if not resolved:
        raise RuntimeError("yt-dlp returned empty video id")
    return resolved


def _cookie_args() -> list[str]:
    cookies_file = os.environ.get("YOUTUBE_COOKIES_FILE", "").strip()
    if cookies_file:
        return ["--cookies", cookies_file]
    browser = os.environ.get("YOUTUBE_COOKIES_BROWSER", "").strip()
    if browser:
        return ["--cookies-from-browser", browser]
    return []


def _find_existing_download(sources_dir: Path, video_id: str) -> Path | None:
    """Return an existing source file for *video_id* if present."""
    # Avoid glob — ``*[id]`` treats brackets as a character class.
    suffixes = (f" [{video_id}].mp3", f" [{video_id}].m4a", f" [{video_id}].webm")
    matches = [p for p in sources_dir.iterdir() if p.is_file() and p.name.endswith(suffixes)]
    if not matches:
        return None
    return max(matches, key=lambda p: p.stat().st_mtime)


def download_youtube_audio(
    url: str,
    *,
    force: bool = False,
    settings: Settings | None = None,
    timeout: int = 900,
) -> Path:
    """Download YouTube audio as MP3 into ``studio-shared/sources/``.

    Returns the path to the downloaded (or cached) MP3 file.
    Idempotent when a file for the same video id already exists unless *force*.
    """
    settings = settings or get_settings()
    ensure_shared_layout(settings)
    ensure_bundled_bin_executable()

    sources_dir = settings.studio_shared_root / "sources"
    sources_dir.mkdir(parents=True, exist_ok=True)

    video_id = get_youtube_video_id(url, timeout=min(timeout, 120))
    if not force:
        existing = _find_existing_download(sources_dir, video_id)
        if existing is not None:
            logger.info("Reusing existing download for %s → %s", video_id, existing)
            return existing

    ytdlp = resolve_bin("yt-dlp")
    output_template = str(sources_dir / OUTPUT_TEMPLATE)

    cmd: list[str] = [
        ytdlp,
        "-x",
        "--audio-format",
        "mp3",
        "--audio-quality",
        "0",
        "--embed-metadata",
        "--no-playlist",
        "--no-warnings",
        "--extractor-args",
        f"youtube:player_client={YT_PLAYER_CLIENTS}",
        "-o",
        output_template,
        "--print",
        "after_move:filepath",
        *(_cookie_args()),
        url,
    ]

    logger.info("Running yt-dlp for %s", video_id)
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip()[-800:]
        raise RuntimeError(f"yt-dlp failed (exit {proc.returncode}): {tail}")

    lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    if lines:
        candidate = Path(lines[-1])
        if candidate.is_file():
            logger.info("Downloaded → %s", candidate)
            return candidate

    downloaded = _find_existing_download(sources_dir, video_id)
    if downloaded is not None:
        logger.info("Downloaded → %s", downloaded)
        return downloaded

    raise RuntimeError(
        f"yt-dlp exited 0 but no output file found for video id {video_id} in {sources_dir}"
    )
