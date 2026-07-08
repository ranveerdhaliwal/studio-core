"""Tests for the multisample keyboard-kit builder."""

import librosa
import numpy as np
import soundfile as sf

from studio_core.multisample import detect_root_midi, multisample


def _sine(freq: float, sr: int = 22050, dur: float = 1.0) -> np.ndarray:
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    return (0.5 * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def test_detect_root_midi_on_a4():
    sr = 22050
    y = _sine(440.0, sr=sr, dur=1.0)  # A4 = MIDI 69
    midi, detected = detect_root_midi(y, sr)
    assert detected is True
    assert midi is not None
    assert abs(midi - 69) <= 1


def test_multisample_builds_zones_and_sfz(tmp_path):
    sr = 22050
    chop = tmp_path / "chop.wav"
    sf.write(str(chop), _sine(440.0, sr=sr, dur=0.5), sr)

    kit = multisample(chop, low="C4", high="C5", name="test_kit", force=True)

    expected_zones = int(librosa.note_to_midi("C5")) - int(librosa.note_to_midi("C4")) + 1
    assert len(kit.zones) == expected_zones
    assert kit.sfz_path is not None and kit.sfz_path.is_file()
    assert (kit.directory / "README.txt").is_file()
    # Every declared zone has a real WAV on disk.
    for z in kit.zones:
        assert (kit.directory / z.filename).is_file()
