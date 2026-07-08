"""Tests for stem layer identification."""

import json

import numpy as np
import soundfile as sf

from studio_core.config import get_settings
from studio_core.identify import _refine_label, identify
from studio_core.library import add_asset, ensure_shared_layout, save_manifest
from studio_core.models import AssetKind, SourceManifest


def test_refine_label_other_melodic():
    traits = {"harmonic_ratio": 0.7, "centroid_hz": 2000, "zcr": 0.02}
    label, conf = _refine_label("other", traits)
    assert "melodic" in label or "hook" in label
    assert conf > 0.5


def test_identify_writes_report(_isolated_shared_root):
    settings = get_settings()
    ensure_shared_layout(settings)
    manifest = SourceManifest(source_id="id_test")
    stem_dir = settings.studio_shared_root / "stems" / "id_test"
    stem_dir.mkdir(parents=True)
    wav = stem_dir / "drums.wav"
    t = np.linspace(0, 1, 44100, endpoint=False)
    sf.write(str(wav), 0.3 * np.sin(2 * np.pi * 200 * t), 44100)
    manifest = add_asset(
        manifest,
        AssetKind.STEM,
        wav,
        meta={"stem": "drums", "pass": "demucs"},
        settings=settings,
    )
    save_manifest(manifest, settings)

    report = identify("id_test", force=True)
    assert report.source_id == "id_test"
    assert len(report.layers) == 1
    assert report.layers[0].stem == "drums"
    assert report.report_path.is_file()
    loaded = json.loads(report.report_path.read_text(encoding="utf-8"))
    assert loaded["layers"][0]["label"] == "drums"
