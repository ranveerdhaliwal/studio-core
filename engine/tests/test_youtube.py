"""Tests for YouTube download helpers."""

import subprocess
from unittest.mock import patch

from studio_core.youtube.download import (
    download_youtube_audio,
    extract_youtube_video_id,
    get_youtube_video_id,
)


def test_extract_youtube_video_id_watch_url():
    assert extract_youtube_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"


def test_extract_youtube_video_id_short_url():
    assert extract_youtube_video_id("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ"


def test_get_youtube_video_id_from_url_without_subprocess():
    assert get_youtube_video_id("https://youtu.be/abc12345678") == "abc12345678"


def test_download_reuses_existing_mp3(tmp_path, monkeypatch):
    monkeypatch.setenv("STUDIO_SHARED_ROOT", str(tmp_path / "shared"))
    from studio_core.config import get_settings

    get_settings.cache_clear()

    sources = tmp_path / "shared" / "sources"
    sources.mkdir(parents=True)
    existing = sources / "Song Title [dQw4w9WgXcQ].mp3"
    existing.write_bytes(b"fake")

    with patch("studio_core.youtube.download.subprocess.run") as mock_run:
        path = download_youtube_audio("https://youtu.be/dQw4w9WgXcQ")
        mock_run.assert_not_called()

    assert path == existing


def test_download_invokes_ytdlp(tmp_path, monkeypatch):
    monkeypatch.setenv("STUDIO_SHARED_ROOT", str(tmp_path / "shared"))
    from studio_core.config import get_settings

    get_settings.cache_clear()

    sources = tmp_path / "shared" / "sources"
    sources.mkdir(parents=True)
    out = sources / "Song Title [dQw4w9WgXcQ].mp3"

    def fake_run(cmd, **kwargs):
        out.write_bytes(b"mp3")
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout=str(out) + "\n", stderr="")

    with patch("studio_core.youtube.download.subprocess.run", side_effect=fake_run) as mock_run:
        path = download_youtube_audio("https://youtu.be/dQw4w9WgXcQ", force=True)

    assert path == out
    assert mock_run.call_count == 1
    joined = " ".join(mock_run.call_args.args[0])
    assert "--audio-format" in joined
    assert "mp3" in joined
