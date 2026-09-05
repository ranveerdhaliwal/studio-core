"""Harvest reusable material from a source/stem/section/file.

Two products:
  * one-shots  — transient-sliced hits/chops (drums, stabs, vocal chops)
  * loops      — tempo-locked, beat-aligned bar loops

Everything is exported as WAV so you can drop it straight into Simpler / a
Drum Rack in Ableton and start playing.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

from studio_core.config import get_settings
from studio_core.library import add_asset, load_manifest, remove_assets, resolve_audio
from studio_core.logging import get_logger
from studio_core.models import AssetKind, SourceManifest

logger = get_logger("harvest")


@dataclass
class Clip:
    kind: str  # oneshot | loop
    index: int
    start: float
    duration: float
    path: Path
    meta: dict


def _load(audio_path: Path) -> tuple[np.ndarray, int, np.ndarray, int]:
    """Return (mono_y, sr_mono, full_data_2d, sr_full)."""
    y, sr = librosa.load(str(audio_path), sr=None, mono=True)
    data, sr_full = sf.read(str(audio_path), always_2d=True)
    return y, sr, data, sr_full


def _slice(data: np.ndarray, sr: int, start: float, end: float) -> np.ndarray:
    return data[int(start * sr) : int(end * sr)]


def extract_oneshots(
    y: np.ndarray,
    sr: int,
    *,
    max_shots: int = 16,
    max_len: float = 1.0,
    min_len: float = 0.05,
) -> list[tuple[float, float, float]]:
    """Return (start, end, peak) tuples for transient-sliced one-shots.

    Onsets are detected with backtracking to the preceding energy minimum so
    slices start at the attack. Ranked by peak amplitude, top ``max_shots`` kept.
    """
    onset_frames = librosa.onset.onset_detect(y=y, sr=sr, backtrack=True)
    onset_times = librosa.frames_to_time(onset_frames, sr=sr)
    if len(onset_times) == 0:
        return []

    duration = len(y) / sr
    candidates: list[tuple[float, float, float]] = []
    for i, start in enumerate(onset_times):
        nxt = onset_times[i + 1] if i + 1 < len(onset_times) else duration
        end = min(nxt, start + max_len)
        if end - start < min_len:
            continue
        seg = y[int(start * sr) : int(end * sr)]
        if seg.size == 0:
            continue
        peak = float(np.abs(seg).max())
        candidates.append((float(start), float(end), peak))

    candidates.sort(key=lambda c: c[2], reverse=True)
    return candidates[:max_shots]


def extract_loops(
    y: np.ndarray,
    sr: int,
    *,
    bars: int = 2,
    beats_per_bar: int = 4,
    max_loops: int = 8,
) -> tuple[float, list[tuple[float, float, float]]]:
    """Return (bpm, [(start, end, rms)]) for consecutive beat-aligned loops."""
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr, trim=False)
    bpm = float(np.atleast_1d(tempo)[0])
    if bpm <= 0:
        return 0.0, []

    beat_times = librosa.frames_to_time(beats, sr=sr)
    duration = len(y) / sr
    start0 = float(beat_times[0]) if len(beat_times) else 0.0
    bar_seconds = beats_per_bar * 60.0 / bpm
    loop_seconds = bars * bar_seconds

    loops: list[tuple[float, float, float]] = []
    start = start0
    while start + loop_seconds <= duration and len(loops) < max_loops:
        end = start + loop_seconds
        seg = y[int(start * sr) : int(end * sr)]
        rms = float(np.sqrt(np.mean(seg**2))) if seg.size else 0.0
        loops.append((round(start, 3), round(end, 3), rms))
        start = end
    return round(bpm, 1), loops


def harvest(
    source_id: str,
    *,
    stem: str | None = None,
    file_path: Path | None = None,
    kind: str = "both",  # oneshots | loops | both
    bars: int = 2,
    max_shots: int = 16,
    max_loops: int = 8,
    oneshot_len: float = 1.0,
    force: bool = False,
) -> tuple[SourceManifest | None, list[Clip]]:
    """Harvest one-shots and/or loops. Returns (manifest, clips)."""
    settings = get_settings()
    audio_path = resolve_audio(source_id, stem=stem, file_path=file_path, settings=settings)
    manifest = None if file_path is not None else load_manifest(source_id, settings)
    label = stem or "full"

    y, sr, data, sr_full = _load(audio_path)
    clips: list[Clip] = []

    if kind in ("oneshots", "both"):
        os_dir = settings.studio_shared_root / "oneshots" / source_id / label
        if force and os_dir.is_dir():
            for f in os_dir.glob("*.wav"):
                f.unlink()
        if manifest is not None and force:
            manifest = remove_assets(
                manifest,
                AssetKind.ONESHOT,
                stem=label,
                settings=settings,
            )
        os_dir.mkdir(parents=True, exist_ok=True)
        shots = extract_oneshots(y, sr, max_shots=max_shots, max_len=oneshot_len)
        for i, (start, end, peak) in enumerate(shots):
            seg = _slice(data, sr_full, start, end)
            out = os_dir / f"oneshot_{i:02d}.wav"
            sf.write(str(out), seg, sr_full)
            clip = Clip("oneshot", i, round(start, 3), round(end - start, 3), out,
                        {"peak": round(peak, 4)})
            clips.append(clip)
            if manifest is not None:
                manifest = add_asset(
                    manifest, AssetKind.ONESHOT, out,
                    meta={"stem": label, "index": i, "start": clip.start,
                          "duration": clip.duration, "peak": round(peak, 4)},
                    settings=settings,
                )

    if kind in ("loops", "both"):
        loop_dir = settings.studio_shared_root / "loops" / source_id / label
        if force and loop_dir.is_dir():
            for f in loop_dir.glob("*.wav"):
                f.unlink()
        if manifest is not None and force:
            manifest = remove_assets(
                manifest,
                AssetKind.LOOP,
                stem=label,
                settings=settings,
            )
        loop_dir.mkdir(parents=True, exist_ok=True)
        bpm, loops = extract_loops(y, sr, bars=bars, max_loops=max_loops)
        for i, (start, end, rms) in enumerate(loops):
            seg = _slice(data, sr_full, start, end)
            out = loop_dir / f"loop_{bars}bar_{int(bpm)}bpm_{i:02d}.wav"
            sf.write(str(out), seg, sr_full)
            clip = Clip("loop", i, start, round(end - start, 3), out,
                        {"bpm": bpm, "bars": bars, "rms": round(rms, 4)})
            clips.append(clip)
            if manifest is not None:
                manifest = add_asset(
                    manifest, AssetKind.LOOP, out,
                    meta={"stem": label, "index": i, "start": start,
                          "duration": clip.duration, "bpm": bpm, "bars": bars,
                          "rms": round(rms, 4)},
                    settings=settings,
                )

    logger.info("Harvested %d clips from %s (%s)", len(clips), source_id, label)
    return manifest, clips
