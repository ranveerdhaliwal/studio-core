"""MIDI pattern generation from a PatternSpec."""

from pathlib import Path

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


def _parse_subdivision(sub: str, steps_per_beat: int) -> list[int]:
    """Convert '8th' / '16th' / 'quarter' to a list of steps hitting every N."""
    sub = sub.lower().strip()
    ratios = {
        "quarter": steps_per_beat,
        "4th": steps_per_beat,
        "8th": max(1, steps_per_beat // 2),
        "16th": max(1, steps_per_beat // 4),
        "32nd": max(1, steps_per_beat // 8),
    }
    step_interval = ratios.get(sub)
    if step_interval is None:
        raise ValueError(f"Unknown subdivision '{sub}' — use quarter/8th/16th/32nd")
    return list(range(1, 999, step_interval))  # caller clips to total_steps


def build_pattern(spec: PatternSpec) -> pretty_midi.PrettyMIDI:
    """Build a PrettyMIDI object from a PatternSpec."""
    total_steps = spec.bars * spec.beats_per_bar * spec.steps_per_beat
    step_duration = 60.0 / spec.bpm / spec.steps_per_beat

    midi = pretty_midi.PrettyMIDI(initial_tempo=spec.bpm)

    is_drums = any(t.instrument.lower() in GM_DRUM_MAP for t in spec.tracks)

    if is_drums:
        drum_inst = pretty_midi.Instrument(program=0, is_drum=True, name="Drums")
        midi.instruments.append(drum_inst)

    for track in spec.tracks:
        is_drum_track = track.instrument.lower() in GM_DRUM_MAP

        # Resolve steps
        if track.subdivision:
            steps = _parse_subdivision(track.subdivision, spec.steps_per_beat)
            steps = [s for s in steps if s <= total_steps]
        else:
            steps = track.steps

        if is_drum_track:
            pitch = GM_DRUM_MAP[track.instrument.lower()]
            inst = drum_inst  # type: ignore[possibly-undefined]
        else:
            pitch = _note_name_to_midi(track.note)
            inst = pretty_midi.Instrument(program=0, is_drum=False, name=track.instrument)
            midi.instruments.append(inst)

        for step in steps:
            if step < 1 or step > total_steps:
                continue
            start = (step - 1) * step_duration
            end = start + step_duration * 0.9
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

    name = output_name or f"pattern_{int(spec.bpm)}bpm_{spec.bars}bar"
    midi_path = shared_path("midi", f"{name}.mid", settings)
    midi.write(str(midi_path))

    total_notes = sum(len(i.notes) for i in midi.instruments)
    duration = midi.get_end_time()
    logger.info(
        "Pattern → %s (%d notes, %.1fs, %.0f BPM)",
        midi_path, total_notes, duration, spec.bpm,
    )
    return midi_path
