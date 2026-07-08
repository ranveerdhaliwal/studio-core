"""Instrument / layer identification for stems and fine splits.

Writes ``studio-shared/reports/<source_id>_identify.json`` — a per-layer label
list with confidence. Shows up in:
  * export folder ``reports/identify.json``
  * HTTP ``GET /api/sources/{id}/identify`` (after running the command)
  * CLI ``studio identify <id>`` stdout
"""

from __future__ import annotations

import json

import librosa
import numpy as np

from studio_core.config import get_settings
from studio_core.library import load_manifest, resolve_asset_path, shared_path
from studio_core.logging import get_logger
from studio_core.models import AssetKind, IdentifyReport, LayerLabel

logger = get_logger("identify")

# Known stem names from separation → default labels.
_STEM_LABELS: dict[str, tuple[str, float]] = {
    "vocals": ("lead vocals", 0.85),
    "backing_vocals": ("backing vocals / hook vox", 0.8),
    "drums": ("drums", 0.9),
    "bass": ("bass / 808", 0.85),
    "other": ("mixed melodic / synth / samples", 0.5),
    "other_instrumental": ("instrumental (no vocals)", 0.75),
    "guitar": ("guitar", 0.8),
    "piano": ("piano / keys", 0.8),
}


def _spectral_traits(y: np.ndarray, sr: int) -> dict[str, float]:
    centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))
    zcr = float(np.mean(librosa.feature.zero_crossing_rate(y)))
    rms = float(np.sqrt(np.mean(y**2)))
    # Harmonic-percussive ratio via energy.
    y_h, y_p = librosa.effects.hpss(y)
    h_energy = float(np.sum(y_h**2))
    p_energy = float(np.sum(y_p**2))
    harmonic_ratio = h_energy / (h_energy + p_energy + 1e-9)
    return {
        "centroid_hz": round(centroid, 1),
        "zcr": round(zcr, 4),
        "rms": round(rms, 4),
        "harmonic_ratio": round(harmonic_ratio, 3),
    }


def _refine_label(stem_name: str, traits: dict[str, float]) -> tuple[str, float]:
    """Adjust generic labels using spectral heuristics."""
    label, conf = _STEM_LABELS.get(stem_name, (stem_name, 0.4))

    if stem_name in ("other", "other_instrumental"):
        if traits["harmonic_ratio"] > 0.65 and traits["centroid_hz"] < 2500:
            return "melodic / sample / hook", min(conf + 0.15, 0.85)
        if traits["zcr"] > 0.08 and traits["harmonic_ratio"] < 0.4:
            return "percussion / FX", min(conf + 0.1, 0.8)
        if traits["centroid_hz"] > 4000:
            return "hats / bright synth", min(conf + 0.1, 0.75)

    if stem_name == "bass" and traits["centroid_hz"] > 500:
        return "bass / 808 (bright)", conf

    return label, conf


def identify(source_id: str, *, force: bool = False) -> IdentifyReport:
    """Label each stem asset for a source."""
    settings = get_settings()
    manifest = load_manifest(source_id, settings)
    if manifest is None:
        raise ValueError(f"No manifest for '{source_id}'")

    report_path = shared_path("reports", f"{source_id}_identify.json", settings)
    if report_path.is_file() and not force:
        return IdentifyReport.model_validate(
            json.loads(report_path.read_text(encoding="utf-8"))
        )

    layers: list[LayerLabel] = []
    stems = manifest.find_assets(AssetKind.STEM)

    for asset in stems:
        stem_name = asset.meta.get("stem", "unknown")
        path = resolve_asset_path(asset.path, settings)
        if not path.is_file():
            continue
        y, sr = librosa.load(str(path), sr=None, mono=True, duration=60.0)
        traits = _spectral_traits(y, sr)
        label, conf = _refine_label(stem_name, traits)
        layers.append(
            LayerLabel(
                stem=stem_name,
                path=str(asset.path),
                label=label,
                confidence=round(conf, 2),
                traits=traits,
                pass_name=asset.meta.get("pass"),
                parent_stem=asset.meta.get("parent_stem"),
            )
        )

    report = IdentifyReport(
        source_id=source_id,
        layers=layers,
        report_path=report_path,
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    logger.info("Identify report %s: %d layers", source_id, len(layers))
    return report
