"""Section detection — split a song (or stem) into structural segments.

Uses beat-synchronous chroma+MFCC features, a self-similarity matrix, and a
Foote checkerboard-kernel novelty curve to find boundaries. Each section is
exported as its own WAV so you can grab "the hook" or "the intro" directly.

Labels are energy-based (low/mid/high), which is honest: reliably naming a
segment "verse" vs "chorus" from audio alone is not something we can promise.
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

logger = get_logger("sections")

_HOP = 512


@dataclass
class Section:
    index: int
    start: float
    end: float
    energy: str  # low | mid | high
    path: Path

    @property
    def duration(self) -> float:
        return round(self.end - self.start, 2)


def _foote_kernel(half: int) -> np.ndarray:
    """Symmetric Gaussian-tapered checkerboard kernel of shape (2*half+1)^2.

    The center row/column are zero (np.sign(0) == 0), which makes the kernel
    antisymmetric under coordinate negation — so a structureless (uniform) SSM
    integrates to zero novelty rather than a spurious DC bias.
    """
    axis = np.arange(-half, half + 1)
    gauss = np.exp(-0.5 * (axis / (0.5 * half)) ** 2)
    taper = np.outer(gauss, gauss)
    signs = np.sign(axis)
    checker = np.outer(signs, signs)
    return taper * checker


def foote_novelty(ssm: np.ndarray, half: int) -> np.ndarray:
    """Foote novelty curve along the diagonal of a self-similarity matrix."""
    n = ssm.shape[0]
    size = 2 * half + 1
    kernel = _foote_kernel(half)
    padded = np.pad(ssm, half, mode="edge")
    novelty = np.zeros(n)
    for i in range(n):
        window = padded[i : i + size, i : i + size]
        novelty[i] = float(np.sum(window * kernel))
    novelty = np.maximum(novelty, 0.0)
    peak = novelty.max()
    # Only normalize a real peak; a (near-)uniform SSM has no structure and
    # dividing by float noise would amplify it into spurious boundaries.
    if peak > 1e-6:
        novelty /= peak
    else:
        novelty[:] = 0.0
    return novelty


def _beat_sync_features(y: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray]:
    """Return (beat-synced normalized feature matrix, beat times)."""
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=_HOP)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13, hop_length=_HOP)
    chroma = librosa.util.normalize(chroma, axis=0)
    mfcc = librosa.util.normalize(mfcc, axis=0)
    feat = np.vstack([chroma, mfcc])

    _, beats = librosa.beat.beat_track(y=y, sr=sr, hop_length=_HOP, trim=False)
    if len(beats) < 4:
        # Too few beats to sync — fall back to raw frames.
        beat_times = librosa.frames_to_time(
            np.arange(feat.shape[1]), sr=sr, hop_length=_HOP
        )
        return feat, beat_times

    feat_sync = librosa.util.sync(feat, beats, aggregate=np.median)
    beat_times = librosa.frames_to_time(beats, sr=sr, hop_length=_HOP)
    return feat_sync, beat_times


def detect_boundaries(
    y: np.ndarray,
    sr: int,
    *,
    min_seconds: float = 8.0,
) -> list[float]:
    """Detect section boundary times (seconds), including 0.0 and the end."""
    duration = float(librosa.get_duration(y=y, sr=sr))
    feat_sync, beat_times = _beat_sync_features(y, sr)
    n = feat_sync.shape[1]

    if n < 8:
        return [0.0, duration]

    # Cosine self-similarity matrix in [0, 1].
    norm = feat_sync / (np.linalg.norm(feat_sync, axis=0, keepdims=True) + 1e-9)
    ssm = norm.T @ norm
    ssm = (ssm + 1.0) / 2.0

    half = int(np.clip(n // 12, 4, 32))
    novelty = foote_novelty(ssm, half)

    # Minimum spacing between boundaries, in beats.
    if len(beat_times) > 1:
        med_beat = float(np.median(np.diff(beat_times)))
    else:
        med_beat = 0.5
    wait = max(1, int(min_seconds / max(med_beat, 1e-3)))

    peaks = librosa.util.peak_pick(
        novelty,
        pre_max=wait,
        post_max=wait,
        pre_avg=wait,
        post_avg=wait,
        delta=0.05,
        wait=wait,
    )

    bounds = [0.0]
    for p in peaks:
        idx = min(int(p), len(beat_times) - 1)
        t = float(beat_times[idx])
        if t - bounds[-1] >= min_seconds:
            bounds.append(round(t, 3))
    if duration - bounds[-1] < min_seconds and len(bounds) > 1:
        bounds[-1] = duration
    else:
        bounds.append(duration)
    return bounds


def _energy_label(rms: float, lo: float, hi: float) -> str:
    if rms <= lo:
        return "low"
    if rms >= hi:
        return "high"
    return "mid"


def sections(
    source_id: str,
    *,
    stem: str | None = None,
    file_path: Path | None = None,
    min_seconds: float = 8.0,
    force: bool = False,
) -> tuple[SourceManifest | None, list[Section]]:
    """Split a source/stem into sections and export each as a WAV.

    Returns (manifest, sections). Manifest is None when a raw --file was used.
    """
    settings = get_settings()
    audio_path = resolve_audio(source_id, stem=stem, file_path=file_path, settings=settings)

    manifest = None if file_path is not None else load_manifest(source_id, settings)

    label = stem or "full"
    out_dir = settings.studio_shared_root / "sections" / source_id / label
    if force and out_dir.is_dir():
        for old in out_dir.glob("*.wav"):
            old.unlink()
    out_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Detecting sections for %s (%s)", source_id, label)
    y, sr = librosa.load(str(audio_path), sr=None, mono=True)
    bounds = detect_boundaries(y, sr, min_seconds=min_seconds)

    # Full-resolution (possibly stereo) audio for clean exports.
    data, sr_full = sf.read(str(audio_path), always_2d=True)

    # Energy thresholds from per-section RMS distribution.
    seg_rms: list[float] = []
    for start, end in zip(bounds[:-1], bounds[1:]):
        seg = y[int(start * sr) : int(end * sr)]
        seg_rms.append(float(np.sqrt(np.mean(seg**2)) if seg.size else 0.0))
    if seg_rms:
        lo = float(np.percentile(seg_rms, 33))
        hi = float(np.percentile(seg_rms, 66))
    else:
        lo = hi = 0.0

    if manifest is not None and force:
        manifest = remove_assets(
            manifest,
            AssetKind.SECTION,
            stem=label,
            settings=settings,
        )

    results: list[Section] = []
    for i, (start, end) in enumerate(zip(bounds[:-1], bounds[1:])):
        energy = _energy_label(seg_rms[i], lo, hi)
        seg = data[int(start * sr_full) : int(end * sr_full)]
        fname = f"{i:02d}_{energy}.wav"
        out_path = out_dir / fname
        sf.write(str(out_path), seg, sr_full)
        sec = Section(index=i, start=round(start, 2), end=round(end, 2), energy=energy, path=out_path)
        results.append(sec)
        if manifest is not None:
            manifest = add_asset(
                manifest,
                AssetKind.SECTION,
                out_path,
                meta={
                    "stem": label,
                    "index": i,
                    "start": sec.start,
                    "end": sec.end,
                    "duration": sec.duration,
                    "energy": energy,
                },
                settings=settings,
            )

    logger.info("Found %d sections for %s (%s)", len(results), source_id, label)
    return manifest, results
