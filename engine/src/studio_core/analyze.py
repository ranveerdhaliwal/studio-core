"""Tempo and beat analysis via librosa."""

from pathlib import Path

import librosa
import numpy as np

from studio_core.config import get_settings
from studio_core.library import load_manifest
from studio_core.logging import get_logger
from studio_core.models import AnalysisResult, AssetKind

logger = get_logger("analyze")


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

    logger.info("BPM=%.1f, %d beats, duration=%.1fs", bpm, len(beat_times), duration)
    return AnalysisResult(
        source_id=source_id,
        bpm=round(bpm, 1),
        beat_times=beat_times,
        duration_seconds=round(duration, 2),
    )
