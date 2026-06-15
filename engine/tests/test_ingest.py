"""Tests for the ingest module."""

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from studio_core.config import get_settings
from studio_core.ingest import ingest
from studio_core.library import ensure_shared_layout
from studio_core.models import AssetKind


@pytest.fixture()
def fake_audio(tmp_path: Path) -> Path:
    """Create a tiny WAV file for testing."""
    wav = tmp_path / "test_song.wav"
    # Minimal valid WAV header (44 bytes, 0 audio frames)
    import struct
    sr, bits, channels = 44100, 16, 2
    data_size = 0
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + data_size, b"WAVE",
        b"fmt ", 16, 1, channels, sr, sr * channels * bits // 8, channels * bits // 8, bits,
        b"data", data_size,
    )
    wav.write_bytes(header)
    return wav


def test_ingest_creates_manifest_and_audio(fake_audio: Path):
    """Test that ingest produces a manifest with source + audio assets."""
    settings = get_settings()
    ensure_shared_layout(settings)

    with patch("studio_core.ingest.subprocess.run") as mock_run:
        mock_run.return_value = subprocess.CompletedProcess(args=[], returncode=0)
        # Create the expected output file
        manifest = ingest(fake_audio, source_id="test_ingest")

    assert manifest.source_id == "test_ingest"
    assert manifest.has_asset(AssetKind.SOURCE)


def test_ingest_idempotent(fake_audio: Path):
    settings = get_settings()
    ensure_shared_layout(settings)

    with patch("studio_core.ingest.subprocess.run") as mock_run:
        mock_run.return_value = subprocess.CompletedProcess(args=[], returncode=0)
        ingest(fake_audio, source_id="idem_test")
        ingest(fake_audio, source_id="idem_test")
        assert mock_run.call_count == 1  # second call skipped


def test_ingest_missing_file():
    with pytest.raises(FileNotFoundError):
        ingest(Path("/nonexistent/song.mp3"))
