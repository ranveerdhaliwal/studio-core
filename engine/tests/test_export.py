"""Tests for the Ableton export assembler."""

import numpy as np
import soundfile as sf

from studio_core.config import get_settings
from studio_core.export import export_ableton
from studio_core.library import add_asset, ensure_shared_layout
from studio_core.models import AssetKind, SourceManifest


def test_export_collects_assets_and_writes_readme(tmp_path):
    settings = get_settings()
    ensure_shared_layout(settings)
    sid = "export_test"
    sr = 22050

    stem = settings.studio_shared_root / "stems" / sid / "drums.wav"
    stem.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(stem), np.zeros(sr, dtype=np.float32), sr)

    m = SourceManifest(source_id=sid)
    add_asset(m, AssetKind.STEM, stem, meta={"stem": "drums"}, settings=settings)

    result = export_ableton(sid, with_analysis=False, force=True)

    assert result.copied.get("stems") == 1
    assert (result.directory / "README.txt").is_file()
    assert (result.directory / "manifest.json").is_file()
    # Stem is renamed to its stem label for browser clarity.
    assert (result.directory / "stems" / "drums.wav").is_file()


def test_export_preserves_stem_folders_for_same_named_clips():
    settings = get_settings()
    ensure_shared_layout(settings)
    sid = "export_clip_collision"
    m = SourceManifest(source_id=sid)

    for stem_name in ("drums", "other"):
        clip = (
            settings.studio_shared_root
            / "oneshots"
            / sid
            / stem_name
            / "oneshot_00.wav"
        )
        clip.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(clip), np.zeros(128, dtype=np.float32), 22050)
        m = add_asset(
            m,
            AssetKind.ONESHOT,
            clip,
            meta={"stem": stem_name},
            settings=settings,
        )

    result = export_ableton(sid, with_analysis=False, force=True)

    assert result.copied["oneshots"] == 2
    assert (result.directory / "oneshots" / "drums" / "oneshot_00.wav").is_file()
    assert (result.directory / "oneshots" / "other" / "oneshot_00.wav").is_file()
