"""Ingest user-provided audio/video — normalize to WAV via ffmpeg."""

import subprocess
from pathlib import Path

from studio_core.binpath import resolve_bin
from studio_core.config import get_settings
from studio_core.library import (
    add_asset,
    ensure_shared_layout,
    get_or_create_manifest,
    shared_path,
    source_id_from_path,
)
from studio_core.logging import get_logger
from studio_core.models import AssetKind, SourceManifest

logger = get_logger("ingest")


def ingest(
    file_path: Path,
    *,
    force: bool = False,
    source_id: str | None = None,
) -> SourceManifest:
    """Normalize a user-provided audio/video file to WAV.

    - Converts to 44100 Hz, 16-bit, stereo WAV via ffmpeg.
    - Idempotent: skips if the AUDIO asset already exists unless force=True.
    """
    file_path = Path(file_path).resolve()
    if not file_path.is_file():
        raise FileNotFoundError(f"Source file not found: {file_path}")

    settings = get_settings()
    ensure_shared_layout(settings)

    sid = source_id or source_id_from_path(file_path)
    manifest = get_or_create_manifest(sid, original_path=file_path, settings=settings)

    if not force and manifest.has_asset(AssetKind.AUDIO):
        logger.info("Audio already ingested for %s — skipping (use --force to redo)", sid)
        return manifest

    # Copy original to sources/
    src_dest = shared_path("sources", file_path.name, settings)
    if not src_dest.exists() or (force and not src_dest.samefile(file_path)):
        import shutil
        shutil.copy2(file_path, src_dest)
        logger.info("Copied source to %s", src_dest)

    if not manifest.has_asset(AssetKind.SOURCE):
        manifest = add_asset(manifest, AssetKind.SOURCE, src_dest, settings=settings)

    # Normalize to audio/ via ffmpeg
    wav_name = f"{sid}.wav"
    wav_path = shared_path("audio", wav_name, settings)

    cmd = [
        resolve_bin("ffmpeg"), "-y",
        "-i", str(file_path),
        "-ar", "44100",
        "-ac", "2",
        "-sample_fmt", "s16",
        "-vn",
        wav_path.as_posix(),
    ]
    logger.info("Running: %s", " ".join(cmd))
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed (exit {proc.returncode}): {proc.stderr[-500:]}")

    logger.info("Normalized audio → %s", wav_path)

    # Remove old audio assets if forcing
    if force:
        manifest.assets = [a for a in manifest.assets if a.kind != AssetKind.AUDIO]

    manifest = add_asset(
        manifest,
        AssetKind.AUDIO,
        wav_path,
        meta={"sample_rate": 44100, "channels": 2, "format": "wav"},
        settings=settings,
    )

    return manifest
