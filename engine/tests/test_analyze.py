"""Tests for the analyze module."""

import struct
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from studio_core.analyze import (
    KRUMHANSL_MAJOR,
    KRUMHANSL_MINOR,
    _key_from_chroma,
    analyze,
)
from studio_core.config import get_settings
from studio_core.library import (
    add_asset,
    ensure_shared_layout,
)
from studio_core.models import AssetKind, SourceManifest


@pytest.fixture()
def source_with_audio(tmp_path: Path) -> str:
    """Create a source manifest pointing to a fake audio file."""
    settings = get_settings()
    ensure_shared_layout(settings)

    sid = "analyze_test"
    audio_path = settings.studio_shared_root / "audio" / f"{sid}.wav"

    # Write a minimal WAV (1 second of silence)
    sr, bits, channels, duration = 44100, 16, 1, 1
    n_samples = sr * duration
    data = b"\x00\x00" * n_samples
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + len(data), b"WAVE",
        b"fmt ", 16, 1, channels, sr, sr * channels * bits // 8, channels * bits // 8, bits,
        b"data", len(data),
    )
    audio_path.write_bytes(header + data)

    m = SourceManifest(source_id=sid)
    m = add_asset(m, AssetKind.AUDIO, audio_path, settings=settings)
    return sid


def test_analyze_returns_result(source_with_audio: str):
    with patch("studio_core.analyze.librosa.load") as mock_load, \
         patch("studio_core.analyze.librosa.beat.beat_track") as mock_beat, \
         patch("studio_core.analyze.librosa.get_duration", return_value=30.0), \
         patch("studio_core.analyze.librosa.frames_to_time", return_value=np.array([0.5, 1.0, 1.5])):
        mock_load.return_value = (np.zeros(44100), 44100)
        mock_beat.return_value = (np.array([120.0]), np.array([22, 44, 66]))

        result = analyze(source_with_audio)
        assert result.bpm == 120.0
        assert len(result.beat_times) == 3
        assert result.duration_seconds == 30.0


def test_key_from_chroma_matches_profile():
    """Feeding a profile back in should recover its own key with high confidence."""
    key, mode, conf = _key_from_chroma(KRUMHANSL_MAJOR)
    assert key == "C"
    assert mode == "major"
    assert conf > 0.5


def test_key_from_chroma_detects_rotated_tonic():
    """Rolling the minor profile by 9 semitones should read as A minor."""
    a_minor = np.roll(KRUMHANSL_MINOR, 9)  # C -> A is +9 semitones
    key, mode, conf = _key_from_chroma(a_minor)
    assert key == "A"
    assert mode == "minor"
    assert conf > 0.5


def test_key_from_chroma_handles_silence():
    """Silence / constant input has no key; must not raise or return NaN."""
    key, mode, conf = _key_from_chroma(np.zeros(12))
    assert key is None
    assert mode is None
    assert conf == 0.0
