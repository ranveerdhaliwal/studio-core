"""Tests for fetch pipeline orchestration."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from studio_core.youtube.fetch import fetch_from_youtube


@pytest.fixture()
def fake_mp3(tmp_path: Path) -> Path:
    p = tmp_path / "track [abc12345678].mp3"
    p.write_bytes(b"fake")
    return p


def test_fetch_runs_full_pipeline(fake_mp3: Path):
    manifest = MagicMock()
    manifest.source_id = "test_source"
    manifest.find_assets.return_value = []

    with (
        patch("studio_core.youtube.fetch.download_youtube_audio", return_value=fake_mp3) as dl,
        patch("studio_core.youtube.fetch.ingest", return_value=manifest) as ing,
        patch("studio_core.separate_pipeline.separate_optimal", return_value=manifest) as sep,
        patch("studio_core.analyze.analyze") as ana,
        patch("studio_core.identify.identify") as ident,
    ):
        result = fetch_from_youtube("https://youtu.be/abc12345678")

    dl.assert_called_once()
    ing.assert_called_once_with(fake_mp3, force=False)
    sep.assert_called_once()
    ana.assert_called_once_with("test_source")
    ident.assert_called_once_with("test_source", force=False)
    assert result.source_id == "test_source"
    assert result.separated is True
    assert result.analyzed is True
    assert result.identified is True


def test_fetch_identify_requires_separate():
    with pytest.raises(ValueError, match="identify_stems requires separate_stems"):
        fetch_from_youtube("https://youtu.be/abc12345678", separate_stems=False, identify_stems=True)
