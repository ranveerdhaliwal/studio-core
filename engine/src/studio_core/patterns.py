"""MIDI pattern generation from a PatternSpec."""

from pathlib import Path
from uuid import uuid4

import pretty_midi

from studio_core.config import get_settings
from studio_core.library import shared_path
from studio_core.logging import get_logger
from studio_core.models import PatternSpec

logger = get_logger("patterns")

# GM drum map subset
GM_DRUM_MAP: dict[str, int] = {
    "kick": 36,
    "snare": 38,
    "rimshot": 37,
    "clap": 39,
    "hihat": 42,
    "hihat_open": 46,
    "tom_low": 45,
    "tom_mid": 47,
    "tom_high": 50,
    "crash": 49,
    "ride": 51,
    "cowbell": 56,
}


def _note_name_to_midi(name: str) -> int:
    """Convert note name like 'C3', 'E1', 'F#4' to MIDI number."""
    if name.isdigit():
        return int(name)
    return pretty_midi.note_name_to_number(name)


def _subdivision_rate(sub: str) -> int:
    """Hits per beat, independent of the resolution used for manual steps."""
    rates = {"quarter": 1, "4th": 1, "8th": 2, "16th": 4, "32nd": 8}
    rate = rates.get(sub.lower().strip())
    if rate is None:
        raise ValueError(f"Unknown subdivision '{sub}' — use quarter/8th/16th/32nd")
    return rate


def validate_pattern(spec: PatternSpec) -> None:
    """Bound the panel's MIDI grid and expanded event count before allocation."""
    beats = spec.bars * spec.beats_per_bar
    grid = beats * spec.steps_per_beat
    # Standard MIDI stores microseconds per quarter note in three bytes.
    if (
        not 4 <= spec.bpm <= 60_000_000
        or min(spec.bars, spec.beats_per_bar, spec.steps_per_beat) < 1
    ):
        raise ValueError("Invalid MIDI tempo or grid")
    if not spec.tracks or grid > 65536 or len(spec.tracks) > 256:
        raise ValueError("Empty or oversized pattern")
    events = 0
    for track in spec.tracks:
        if not track.instrument.strip() or not 1 <= track.velocity <= 127:
            raise ValueError("Invalid instrument or velocity")
        if track.subdivision:
            events += beats * _subdivision_rate(track.subdivision)
        else:
            if not track.steps or any(step < 1 or step > grid for step in track.steps):
                raise ValueError("Missing or invalid steps")
            events += len(track.steps)
        if events > 65536:
            raise ValueError("Too many events")


def build_pattern(spec: PatternSpec) -> pretty_midi.PrettyMIDI:
    """Build a PrettyMIDI object from a PatternSpec."""
    beats = spec.bars * spec.beats_per_bar

    midi = pretty_midi.PrettyMIDI(initial_tempo=spec.bpm)

    drum_inst = pretty_midi.Instrument(program=0, is_drum=True, name="Drums")
    if any(t.instrument.lower() in GM_DRUM_MAP for t in spec.tracks):
        midi.instruments.append(drum_inst)

    for track in spec.tracks:
        is_drum_track = track.instrument.lower() in GM_DRUM_MAP

        rate = _subdivision_rate(track.subdivision) if track.subdivision else spec.steps_per_beat
        total_steps = beats * rate
        step_duration = 60.0 / spec.bpm / rate
        length = 0.9 * min(step_duration, 60.0 / spec.bpm / spec.steps_per_beat)
        steps = range(1, total_steps + 1) if track.subdivision else track.steps

        if is_drum_track:
            pitch = GM_DRUM_MAP[track.instrument.lower()]
            inst = drum_inst
        else:
            pitch = _note_name_to_midi(track.note)
            inst = pretty_midi.Instrument(program=0, is_drum=False, name=track.instrument)
            midi.instruments.append(inst)

        for step in steps:
            if step < 1 or step > total_steps:
                continue
            start = (step - 1) * step_duration
            end = start + length
            note = pretty_midi.Note(
                velocity=track.velocity,
                pitch=pitch,
                start=start,
                end=end,
            )
            inst.notes.append(note)

    return midi


def generate_pattern(
    spec: PatternSpec,
    *,
    output_name: str | None = None,
) -> Path:
    """Build MIDI from a PatternSpec and write to the shared midi/ folder."""
    settings = get_settings()
    midi = build_pattern(spec)

    name = output_name or f"pattern_{int(spec.bpm)}bpm_{spec.bars}bar_{uuid4().hex[:12]}"
    midi_path = shared_path("midi", f"{name}.mid", settings)
    midi.write(str(midi_path))

    total_notes = sum(len(i.notes) for i in midi.instruments)
    duration = midi.get_end_time()
    logger.info(
        "Pattern → %s (%d notes, %.1fs, %.0f BPM)",
        midi_path,
        total_notes,
        duration,
        spec.bpm,
    )
    return midi_path
