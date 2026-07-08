"""Tempo and beat analysis via librosa."""

from pathlib import Path

import librosa
import numpy as np

from studio_core.config import get_settings
from studio_core.library import load_manifest
from studio_core.logging import get_logger
from studio_core.models import AnalysisResult, AssetKind

logger = get_logger("analyze")

# Pitch classes indexed 0..11 starting at C.
PITCH_CLASSES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

# Krumhansl-Kessler key profiles (tonic at index 0).
KRUMHANSL_MAJOR = np.array(
    [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
)
KRUMHANSL_MINOR = np.array(
    [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
)


def _key_from_chroma(chroma_mean: np.ndarray) -> tuple[str | None, str | None, float]:
    """Estimate key from a 12-bin mean chroma vector via profile correlation.

    Correlates the chroma against the Krumhansl-Kessler major/minor profiles
    rotated to each of the 12 tonics; returns (key, mode, confidence).

    Confidence is the top correlation scaled by its margin over the runner-up,
    so a clear winner scores higher than an ambiguous one. Returns (None, None,
    0.0) when the input carries no usable pitch information (e.g. silence).
    """
    chroma_mean = np.asarray(chroma_mean, dtype=float).ravel()
    if chroma_mean.shape[0] != 12 or not np.any(chroma_mean) or np.std(chroma_mean) == 0:
        return None, None, 0.0

    candidates: list[tuple[float, str, str]] = []
    for tonic in range(12):
        for profile, mode in ((KRUMHANSL_MAJOR, "major"), (KRUMHANSL_MINOR, "minor")):
            rotated = np.roll(profile, tonic)
            corr = float(np.corrcoef(rotated, chroma_mean)[0, 1])
            if np.isnan(corr):
                return None, None, 0.0
            candidates.append((corr, PITCH_CLASSES[tonic], mode))

    candidates.sort(key=lambda c: c[0], reverse=True)
    top_corr, key, mode = candidates[0]
    second_corr = candidates[1][0]
    # Scale the raw correlation by how decisively it beats the runner-up.
    margin = max(0.0, top_corr - second_corr)
    confidence = max(0.0, top_corr) * (0.5 + 0.5 * min(1.0, margin / 0.1))
    return key, mode, round(confidence, 3)


def detect_key(y: np.ndarray, sr: int) -> tuple[str | None, str | None, float]:
    """Detect musical key/mode of an audio signal.

    Uses the harmonic component's CQT chroma averaged over time, then matches
    against Krumhansl-Kessler profiles. Robust to percussion via HPSS.
    """
    try:
        y_harmonic = librosa.effects.harmonic(y, margin=4)
        chroma = librosa.feature.chroma_cqt(y=y_harmonic, sr=sr)
        chroma_mean = chroma.mean(axis=1)
        return _key_from_chroma(chroma_mean)
    except Exception as exc:  # noqa: BLE001 - key detection is best-effort
        logger.warning("Key detection failed: %s", exc)
        return None, None, 0.0


def analyze(
    source_id: str,
    *,
    stem: str | None = None,
    file_path: Path | None = None,
) -> AnalysisResult:
    """Estimate BPM and beat positions for a source or stem.

    Returns an AnalysisResult with bpm, beat_times, and duration.
    """
    settings = get_settings()

    if file_path is not None:
        audio_path = Path(file_path).resolve()
    else:
        manifest = load_manifest(source_id, settings)
        if manifest is None:
            raise ValueError(f"No manifest for source '{source_id}'")

        if stem is not None:
            assets = manifest.find_assets(AssetKind.STEM, stem=stem)
            if not assets:
                raise ValueError(f"No '{stem}' stem for '{source_id}'")
            audio_path = Path(assets[0].path)
        else:
            assets = manifest.find_assets(AssetKind.AUDIO)
            if not assets:
                raise ValueError(f"No audio for '{source_id}'")
            audio_path = Path(assets[0].path)

    if not audio_path.is_file():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    logger.info("Analyzing %s", audio_path)
    y, sr = librosa.load(str(audio_path), sr=None)
    duration = float(librosa.get_duration(y=y, sr=sr))

    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    bpm = float(np.atleast_1d(tempo)[0])
    beat_times = librosa.frames_to_time(beat_frames, sr=sr).tolist()

    key, mode, key_confidence = detect_key(y, sr)

    logger.info(
        "BPM=%.1f, %d beats, duration=%.1fs, key=%s %s (conf=%.2f)",
        bpm, len(beat_times), duration, key or "?", mode or "", key_confidence,
    )
    return AnalysisResult(
        source_id=source_id,
        bpm=round(bpm, 1),
        beat_times=beat_times,
        duration_seconds=round(duration, 2),
        key=key,
        mode=mode,
        key_confidence=key_confidence,
    )
