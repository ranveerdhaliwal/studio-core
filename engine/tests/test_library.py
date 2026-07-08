"""Tests for library I/O functions."""

from pathlib import Path

from studio_core.config import get_settings
from studio_core.library import (
    add_asset,
    ensure_shared_layout,
    get_or_create_manifest,
    load_manifest,
    save_manifest,
    shared_path,
    source_id_from_path,
)
from studio_core.models import AssetKind, SourceManifest


def test_ensure_shared_layout_creates_subdirs():
    settings = get_settings()
    created = ensure_shared_layout(settings)
    assert len(created) == len(settings.shared_subdirs())
    for d in settings.shared_subdirs():
        assert d.is_dir()

    # Idempotent
    created2 = ensure_shared_layout(settings)
    assert len(created2) == 0


def test_source_id_from_path():
    sid = source_id_from_path(Path("/tmp/My Song (1).mp3"))
    assert "My_Song__1_" in sid
    assert len(sid) > 10


def test_manifest_roundtrip():
    settings = get_settings()
    ensure_shared_layout(settings)

    m = SourceManifest(source_id="test_rt", original_path=Path("/tmp/song.wav"))
    path = save_manifest(m, settings)
    assert path.is_file()

    loaded = load_manifest("test_rt", settings)
    assert loaded is not None
    assert loaded.source_id == "test_rt"


def test_get_or_create_manifest():
    settings = get_settings()
    ensure_shared_layout(settings)

    m1 = get_or_create_manifest("new_one", Path("/tmp/x.wav"), settings)
    assert m1.source_id == "new_one"
    assert load_manifest("new_one", settings) is None  # not saved yet

    save_manifest(m1, settings)
    m2 = get_or_create_manifest("new_one", settings=settings)
    assert m2.source_id == "new_one"


def test_add_asset():
    settings = get_settings()
    ensure_shared_layout(settings)

    m = SourceManifest(source_id="add_test")
    m = add_asset(m, AssetKind.AUDIO, Path("/tmp/x.wav"), meta={"sr": 44100}, settings=settings)
    assert len(m.assets) == 1
    assert m.assets[0].kind == AssetKind.AUDIO

    loaded = load_manifest("add_test", settings)
    assert loaded is not None
    assert len(loaded.assets) == 1


def test_shared_path():
    settings = get_settings()
    ensure_shared_layout(settings)
    p = shared_path("loops", "test.wav", settings)
    assert "loops" in str(p)
    assert p.parent.is_dir()
