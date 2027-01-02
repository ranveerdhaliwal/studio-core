"""Ingest user-provided audio/video — normalize to WAV via ffmpeg."""

import subprocess
import tempfile
import wave
from pathlib import Path

from studio_core.binpath import resolve_bin
from studio_core.config import get_settings
from studio_core.library import (
    add_asset,
    ensure_shared_layout,
    get_or_create_manifest,
    resolve_asset_path,
    shared_path,
    source_id_from_path,
    store_original,
)
from studio_core.logging import get_logger
from studio_core.models import AssetKind, AssetRecord, SourceManifest

logger = get_logger("ingest")


_SAMPLE_RATE = 44100
_CHANNELS = 2
_SAMPLE_WIDTH = 2


def _is_normalized_wav(path: Path) -> bool:
    """Check the PCM format and last advertised frame without loading the whole WAV."""
    try:
        with wave.open(str(path), "rb") as audio:
            if (
                audio.getframerate() != _SAMPLE_RATE
                or audio.getnchannels() != _CHANNELS
                or audio.getsampwidth() != _SAMPLE_WIDTH
                or audio.getcomptype() != "NONE"
                or not audio.getnframes()
            ):
                return False
            audio.setpos(audio.getnframes() - 1)
            return len(audio.readframes(1)) == _CHANNELS * _SAMPLE_WIDTH
    except (EOFError, OSError, wave.Error):
        return False


def ingest(
    file_path: Path,
    *,
    force: bool = False,
    source_id: str | None = None,
) -> SourceManifest:
    """Normalize a user-provided audio/video file to WAV.

    - Converts to 44100 Hz, 16-bit, stereo WAV via ffmpeg.
    - Idempotent: skips a valid normalized WAV unless force=True.
    """
    file_path = Path(file_path).resolve()
    if not file_path.is_file():
        raise FileNotFoundError(f"Source file not found: {file_path}")

    settings = get_settings()
    ensure_shared_layout(settings)

    sid = source_id or source_id_from_path(file_path)
    manifest = get_or_create_manifest(sid, original_path=file_path, settings=settings)

    if not force:
        for asset in manifest.find_assets(AssetKind.AUDIO):
            existing = resolve_asset_path(asset.path, settings)
            if existing.is_file() and _is_normalized_wav(existing):
                logger.info("Audio already ingested for %s — skipping (use --force to redo)", sid)
                return manifest

    src_dest = shared_path("sources", file_path.name, settings)
    if src_dest.absolute() != file_path:
        with file_path.open("rb") as source:
            src_dest = store_original(source, src_dest)

    # Normalize the preserved bytes. A failed or interrupted conversion must
    # leave the last good WAV and the published manifest untouched.
    wav_path = shared_path("audio", f"{sid}.wav", settings)
    with tempfile.TemporaryDirectory(dir=wav_path.parent) as staging:
        output = Path(staging) / "normalized.wav"
        cmd = [
            resolve_bin("ffmpeg"),
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-protocol_whitelist",
            "file",
            "-i",
            str(src_dest),
            "-map",
            "0:a:0",
            "-ar",
            str(_SAMPLE_RATE),
            "-ac",
            str(_CHANNELS),
            "-sample_fmt",
            "s16",
            "-abort_on",
            "empty_output",
            str(output),
        ]
        proc = subprocess.run(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Audio conversion failed (ffmpeg exit {proc.returncode})")
        if not _is_normalized_wav(output):
            raise RuntimeError("Audio conversion produced an invalid normalized WAV")
        output.replace(wav_path)

    manifest.assets = [
        a for a in manifest.assets if a.kind not in {AssetKind.SOURCE, AssetKind.AUDIO}
    ]
    manifest.assets.append(AssetRecord(kind=AssetKind.SOURCE, path=src_dest))
    return add_asset(
        manifest,
        AssetKind.AUDIO,
        wav_path,
        meta={"sample_rate": _SAMPLE_RATE, "channels": _CHANNELS, "format": "wav"},
        settings=settings,
    )
