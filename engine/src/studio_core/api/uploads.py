"""Stage uploads without replacing the source of a previous ingest."""

import subprocess
from pathlib import Path

from fastapi import HTTPException, UploadFile

from studio_core.binpath import resolve_bin
from studio_core.library import shared_path, store_original, validate_path_component


def _check_audio(path: Path) -> None:
    try:
        probe = subprocess.run(
            [
                resolve_bin("ffmpeg"),
                "-nostdin",
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-i",
                str(path),
                "-map",
                "0:a:0",
                "-frames:a",
                "1",
                "-ac",
                "1",
                "-f",
                "s16le",
                "pipe:1",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HTTPException(503, "Audio inspection unavailable") from exc
    if probe.returncode or not probe.stdout:
        raise HTTPException(422, "Choose a readable file with an audio track")


def save_upload(file: UploadFile) -> Path:
    """Publish only complete files. Equal retries reuse the same source ID."""
    filename = file.filename or "upload.wav"
    try:
        validate_path_component(filename, label="upload filename")
        destination = shared_path("sources", filename)
    except (ValueError, OSError) as exc:
        raise HTTPException(422, "Invalid upload name") from exc
    # Leave room for the source ID suffix and a possible name collision.
    if len(filename.encode()) > 220:
        raise HTTPException(422, "Shorten the upload filename")
    try:
        return store_original(file.file, destination, inspect=_check_audio)
    except FileExistsError as exc:
        raise HTTPException(409, str(exc)) from exc
    except OSError as exc:
        raise HTTPException(503, "Upload storage unavailable") from exc
