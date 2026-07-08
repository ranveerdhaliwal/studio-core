"""Tests for one-shot / loop harvesting."""

import numpy as np
import soundfile as sf

from studio_core.harvest import extract_loops, extract_oneshots, harvest
from studio_core.config import get_settings
from studio_core.library import add_asset, ensure_shared_layout
from studio_core.models import AssetKind, SourceManifest


def _click_train(sr: int = 22050, n_clicks: int = 8, gap: float = 0.5) -> np.ndarray:
    """Impulses separated by `gap` seconds — clear transients for onset tests."""
    y = np.zeros(int(sr * gap * n_clicks))
    for i in range(n_clicks):
        idx = int(i * gap * sr)
        y[idx : idx + 200] = np.hanning(200)
    return y.astype(np.float32)


def _beat_track_audio(sr: int = 22050, bpm: float = 120.0, seconds: float = 8.0) -> np.ndarray:
    """A librosa click track — reliably beat-trackable, unlike raw impulses."""
    import librosa

    period = 60.0 / bpm
    times = np.arange(0.0, seconds, period)
    return librosa.clicks(times=times, sr=sr, length=int(sr * seconds)).astype(np.float32)


def test_extract_oneshots_finds_transients():
    sr = 22050
    y = _click_train(sr, n_clicks=6, gap=0.5)
    shots = extract_oneshots(y, sr, max_shots=10)
    # Should find several distinct hits, all within bounds and non-trivial.
    assert 3 <= len(shots) <= 10
    for start, end, peak in shots:
        assert 0.0 <= start < end
        assert peak > 0.0


def test_extract_loops_are_bounded_and_nonoverlapping():
    sr = 22050
    y = _beat_track_audio(sr, bpm=120.0, seconds=8.0)
    bpm, loops = extract_loops(y, sr, bars=1, max_loops=8)
    assert bpm > 0
    assert len(loops) >= 1
    duration = len(y) / sr
    prev_end = 0.0
    for start, end, _rms in loops:
        assert start >= prev_end - 1e-2
        assert end <= duration + 1e-2  # stored bounds are rounded to 3 dp
        prev_end = end


def test_harvest_end_to_end_writes_files(tmp_path):
    settings = get_settings()
    ensure_shared_layout(settings)
    sid = "harvest_test"
    sr = 22050
    audio = settings.studio_shared_root / "audio" / f"{sid}.wav"
    sf.write(str(audio), _click_train(sr, n_clicks=8, gap=0.5), sr)

    m = SourceManifest(source_id=sid)
    add_asset(m, AssetKind.AUDIO, audio, settings=settings)

    manifest, clips = harvest(sid, kind="both", bars=1, force=True)
    assert manifest is not None
    assert any(c.kind == "oneshot" for c in clips)
    for c in clips:
        assert c.path.is_file()
