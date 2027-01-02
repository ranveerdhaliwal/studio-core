"""Tests for the pattern generation module."""

from studio_core.config import get_settings
from studio_core.library import ensure_shared_layout
from studio_core.models import PatternSpec, TrackPattern
from studio_core.patterns import build_pattern, generate_pattern


def test_build_pattern_basic():
    spec = PatternSpec(
        bpm=120,
        bars=1,
        tracks=[
            TrackPattern(instrument="kick", steps=[1, 5]),
            TrackPattern(instrument="snare", steps=[5]),
        ],
    )
    midi = build_pattern(spec)
    assert len(midi.instruments) >= 1
    total_notes = sum(len(i.notes) for i in midi.instruments)
    assert total_notes == 3  # 2 kick + 1 snare


def test_build_pattern_subdivision():
    spec = PatternSpec(
        bpm=120,
        bars=1,
        beats_per_bar=4,
        steps_per_beat=4,
        tracks=[
            TrackPattern(instrument="hihat", subdivision="16th"),
        ],
    )
    midi = build_pattern(spec)
    total_notes = sum(len(i.notes) for i in midi.instruments)
    assert total_notes == 16  # 4 beats * 4 steps


def test_build_pattern_with_bass():
    spec = PatternSpec(
        bpm=100,
        bars=1,
        tracks=[
            TrackPattern(instrument="bass", subdivision="8th", note="E1"),
        ],
    )
    midi = build_pattern(spec)
    bass_inst = [i for i in midi.instruments if not i.is_drum]
    assert len(bass_inst) == 1
    assert len(bass_inst[0].notes) == 8  # 4 beats * 2 per beat


def test_generate_pattern_writes_file():
    settings = get_settings()
    ensure_shared_layout(settings)

    spec = PatternSpec(
        bpm=120,
        bars=2,
        tracks=[
            TrackPattern(instrument="kick", steps=[1, 5, 9, 13]),
        ],
    )
    path = generate_pattern(spec, output_name="test_pattern")
    assert path.is_file()
    assert path.suffix == ".mid"


def test_32nd_subdivision_is_twice_as_fast_as_16th_on_default_grid():
    spec = PatternSpec(bars=1, tracks=[TrackPattern(instrument="hihat", subdivision="32nd")])
    notes = build_pattern(spec).instruments[0].notes
    assert len(notes) == 32
    assert notes[1].start == 0.0625
