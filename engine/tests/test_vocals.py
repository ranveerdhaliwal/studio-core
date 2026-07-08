"""Tests for vocal analysis helpers."""

import numpy as np

from studio_core.vocals import _pitch_snap_ratio, _vibrato_depth


def test_pitch_snap_ratio_perfect_tones():
    # A4=440, B4=493.88 — both on semitone grid
    f0 = np.array([440.0, 493.88, 440.0, 493.88])
    assert _pitch_snap_ratio(f0) == 1.0


def test_pitch_snap_ratio_unvoiced_ignored():
    f0 = np.array([np.nan, 0.0, 440.0])
    assert _pitch_snap_ratio(f0) == 1.0


def test_vibrato_depth_wider_with_modulation():
    flat = np.full(200, 220.0)
    wobble = 220.0 * 2 ** (0.15 * np.sin(np.linspace(0, 8 * np.pi, 200)))
    flat_depth = _vibrato_depth(flat, sr=22050, hop=512)
    wobble_depth = _vibrato_depth(wobble, sr=22050, hop=512)
    assert wobble_depth > flat_depth
