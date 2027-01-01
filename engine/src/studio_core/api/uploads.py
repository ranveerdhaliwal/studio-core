"""Stage uploads without replacing the source of a previous ingest."""

import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

from fastapi import HTTPException, UploadFile

from studio_core.binpath import resolve_bin
from studio_core.library import shared_path, validate_path_component


def _check_audio(path: Path) -> None:
    try:
        probe = subprocess.run(
            [
                resolve_bin("ffprobe"),
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=index",
                "-of",
                "csv=p=0",
                str(path),
            ],
            capture_output=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HTTPException(503, "Audio inspection unavailable") from exc
    if probe.returncode or not probe.stdout.strip():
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
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        path = Path(staging) / filename
        digest = hashlib.sha256()
        with path.open("wb") as stream:
            while chunk := file.file.read(1024 * 1024):
                stream.write(chunk)
                digest.update(chunk)
        _check_audio(path)
        alternate = destination.with_name(
            f"{destination.stem}-{digest.hexdigest()[:16]}{destination.suffix}"
        )
        for candidate in (destination, alternate):
            try:
                # A same-filesystem link publishes atomically without clobbering
                # a concurrent upload. Removing the staged link is safe.
                os.link(path, candidate)
            except FileExistsError:
                if candidate.is_symlink() or not candidate.is_file():
                    continue
                with candidate.open("rb") as previous:
                    if hashlib.file_digest(previous, "sha256").digest() != digest.digest():
                        continue
            return candidate
    raise HTTPException(409, "Name already in use. Rename the file and retry.")
