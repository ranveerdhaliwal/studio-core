"""Vocal production analysis — pitch contour, key, autotune likelihood.

Analyzes an isolated vocal stem (or file) and writes a JSON report to
``studio-shared/reports/<source_id>_vocals.json``. The report is copied into
``export-ableton`` under ``reports/`` and surfaced via the HTTP API.

This is heuristic, not a plugin preset generator — but ``autotune_likelihood``
and ``pitch_snap_ratio`` tell you how hard the vocal is tuned.
"""

from __future__ import annotations

import json
from pathlib import Path

import librosa
import numpy as np

from studio_core.analyze import detect_key
from studio_core.config import get_settings
from studio_core.library import resolve_audio, shared_path
from studio_core.logging import get_logger
from studio_core.models import VocalReport

logger = get_logger("vocals")

def _pitch_snap_ratio(f0: np.ndarray) -> float:
    """Fraction of voiced frames within 25 cents of a semitone."""
    voiced = f0[np.isfinite(f0) & (f0 > 0)]
    if voiced.size == 0:
        return 0.0
    midi = librosa.hz_to_midi(voiced)
    cents_off = np.abs(midi - np.round(midi)) * 100.0
    return float(np.mean(cents_off < 25.0))


def _vibrato_depth(f0: np.ndarray, sr: int, hop: int) -> float:
    """RMS of detrended pitch in cents — low = flat/autotuned."""
    voiced = f0[np.isfinite(f0) & (f0 > 0)]
    if voiced.size < 10:
        return 0.0
    midi = librosa.hz_to_midi(voiced)
    # Smooth and measure residual.
    if len(midi) < 5:
        return 0.0
    smooth = np.convolve(midi, np.ones(5) / 5.0, mode="same")
    residual_cents = (midi - smooth) * 100.0
    return float(np.sqrt(np.mean(residual_cents**2)))


def _autotune_likelihood(snap: float, vibrato_cents: float) -> float:
    """Combine snap-to-semitone and low vibrato into 0..1 score."""
    snap_score = min(1.0, snap)
    flat_score = max(0.0, 1.0 - vibrato_cents / 80.0)
    return round(0.65 * snap_score + 0.35 * flat_score, 3)


def analyze_vocals(
    source_id: str,
    *,
    stem: str = "vocals",
    file_path: Path | None = None,
    force: bool = False,
) -> VocalReport:
    """Analyze pitch characteristics of a vocal stem."""
    settings = get_settings()
    audio_path = resolve_audio(source_id, stem=stem, file_path=file_path, settings=settings)

    report_path = shared_path("reports", f"{source_id}_vocals.json", settings)
    if report_path.is_file() and not force:
        data = json.loads(report_path.read_text(encoding="utf-8"))
        return VocalReport.model_validate(data)

    y, sr = librosa.load(str(audio_path), sr=None, mono=True)
    duration = float(librosa.get_duration(y=y, sr=sr))

    hop = 512
    f0, voiced_flag, _ = librosa.pyin(
        y,
        fmin=librosa.note_to_hz("C2"),
        fmax=librosa.note_to_hz("C7"),
        sr=sr,
        hop_length=hop,
    )

    voiced = f0[np.isfinite(f0) & (f0 > 0)]
    median_hz = float(np.median(voiced)) if voiced.size else 0.0
    snap = _pitch_snap_ratio(f0)
    vibrato = _vibrato_depth(f0, sr, hop)
    likelihood = _autotune_likelihood(snap, vibrato)

    key, mode, key_conf = detect_key(y, sr)

    # Downsample pitch contour for the report (max ~500 points).
    times = librosa.frames_to_time(np.arange(len(f0)), sr=sr, hop_length=hop)
    step = max(1, len(times) // 500)
    contour = [
        {"t": round(float(times[i]), 3), "hz": round(float(f0[i]), 2)}
        for i in range(0, len(f0), step)
        if np.isfinite(f0[i]) and f0[i] > 0
    ]

    report = VocalReport(
        source_id=source_id,
        stem=stem,
        duration_seconds=round(duration, 2),
        median_f0_hz=round(median_hz, 2),
        key=key,
        mode=mode,
        key_confidence=key_conf,
        pitch_snap_ratio=round(snap, 3),
        vibrato_depth_cents=round(vibrato, 2),
        autotune_likelihood=likelihood,
        pitch_contour=contour,
        report_path=report_path,
        notes=_interpret(likelihood, snap, vibrato),
    )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    logger.info(
        "Vocal report %s: autotune_likelihood=%.2f snap=%.2f",
        source_id, likelihood, snap,
    )
    return report


def _interpret(likelihood: float, snap: float, vibrato: float) -> str:
    if likelihood >= 0.7:
        return (
            "Strong autotune/pitch-correction signature — heavy semitone snapping, "
            "limited natural vibrato."
        )
    if likelihood >= 0.45:
        return "Moderate tuning — some pitch correction or very controlled delivery."
    if vibrato > 50:
        return "Natural vibrato present — likely little or no hard autotune."
    return "Inconclusive — check pitch contour; may be dry rap or noisy stem."
