"""Tests for the ingest module."""

import subprocess
import wave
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
    with wave.open(str(wav), "wb") as stream:
        stream.setparams((2, 2, 44100, 0, "NONE", ""))
        stream.writeframes(bytes(128))
    return wav


def fake_conversion(cmd, **kwargs):
    Path(cmd[-1]).write_bytes(Path(cmd[cmd.index("-i") + 1]).read_bytes())
    return subprocess.CompletedProcess(args=cmd, returncode=0)


def test_ingest_creates_manifest_and_audio(fake_audio: Path):
    """Test that ingest produces a manifest with source + audio assets."""
    settings = get_settings()
    ensure_shared_layout(settings)

    with patch("studio_core.ingest.subprocess.run") as mock_run:
        mock_run.side_effect = fake_conversion
        manifest = ingest(fake_audio, source_id="test_ingest")

    assert manifest.source_id == "test_ingest"
    assert manifest.has_asset(AssetKind.SOURCE)
    assert manifest.has_asset(AssetKind.AUDIO)


def test_ingest_idempotent(fake_audio: Path):
    settings = get_settings()
    ensure_shared_layout(settings)

    with patch("studio_core.ingest.subprocess.run") as mock_run:
        mock_run.side_effect = fake_conversion
        ingest(fake_audio, source_id="idem_test")
        ingest(fake_audio, source_id="idem_test")
        assert mock_run.call_count == 1  # second call skipped


def test_ingest_missing_file():
    with pytest.raises(FileNotFoundError):
        ingest(Path("/nonexistent/song.mp3"))


def write_cached_wav(path: Path, rate: int, channels: int, width: int):
    with wave.open(str(path), "wb") as stream:
        stream.setparams((channels, width, rate, 0, "NONE", ""))
        stream.writeframes(bytes(32 * channels * width))


@pytest.mark.parametrize(
    ("rate", "channels", "width"),
    [(8000, 1, 2), (8000, 2, 2), (44100, 1, 2), (44100, 2, 3)],
    ids=["reported-mismatch", "rate", "channels", "sample-width"],
)
def test_retry_repairs_wrong_wav_format(fake_audio, rate, channels, width):
    initial = ingest(fake_audio)
    cached = initial.find_assets(AssetKind.AUDIO)[0].path
    write_cached_wav(cached, rate, channels, width)

    repaired = ingest(fake_audio)
    assert repaired.source_id == initial.source_id
    (asset,) = repaired.find_assets(AssetKind.AUDIO)
    assert asset.path == cached
    with wave.open(str(cached), "rb") as stream:
        assert stream.getframerate() == asset.meta["sample_rate"] == 44100
        assert stream.getnchannels() == asset.meta["channels"] == 2
        assert stream.getsampwidth() == 2
        assert stream.getnframes() == 32
    with patch("studio_core.ingest.subprocess.run") as converter:
        assert ingest(fake_audio) == repaired
        converter.assert_not_called()


@pytest.mark.parametrize("exit_code", [1, 0], ids=["failed", "wrong-output-format"])
def test_failed_cache_repair_preserves_files_and_metadata(fake_audio, exit_code):
    initial = ingest(fake_audio)
    cached = initial.find_assets(AssetKind.AUDIO)[0].path
    original = initial.find_assets(AssetKind.SOURCE)[0].path
    metadata = get_settings().studio_shared_root / "manifests" / f"{initial.source_id}.json"
    write_cached_wav(cached, 8000, 1, 2)
    before = {p: p.read_bytes() for p in (fake_audio, original, cached, metadata)}

    def bad_conversion(cmd, **kwargs):
        write_cached_wav(Path(cmd[-1]), 22050, 2, 2)
        return subprocess.CompletedProcess(cmd, returncode=exit_code)

    with patch("studio_core.ingest.subprocess.run", side_effect=bad_conversion):
        with pytest.raises(RuntimeError, match="Audio conversion"):
            ingest(fake_audio)
    assert {p: p.read_bytes() for p in before} == before
    assert list(cached.parent.iterdir()) == [cached]
