"""Tests for MiniMax Music 3 generate backend (no GPU / no 63 GB weights)."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from studio_core.config import get_settings
from studio_core.generate import generate
from studio_core.generate_music3 import (
    duration_to_max_new_tokens,
    generate_music3,
    music3_status,
    output_name,
)
from studio_core.models import GenerateRequest


def test_duration_to_max_new_tokens():
    assert duration_to_max_new_tokens(1.0) == 25
    assert duration_to_max_new_tokens(30.0) == 750
    assert duration_to_max_new_tokens(400.0) == 9000


def test_output_name_stable():
    req = GenerateRequest(
        prompt="acoustic pop",
        lyrics="[Verse]\nhi",
        duration=30.0,
        seed=7,
        backend="music3",
    )
    assert output_name(req).startswith("music3_acoustic_pop_")
    assert output_name(req) == output_name(req)


def test_music3_status_missing_by_default():
    status = music3_status()
    assert status.via == "missing"
    assert status.ready is False
    assert "weights" in status.detail or "venv" in status.detail


def test_generate_music3_requires_lyrics():
    req = GenerateRequest(prompt="trap", backend="music3")
    with pytest.raises(ValueError, match="lyrics"):
        generate_music3(req)


def test_generate_unknown_backend():
    req = GenerateRequest(prompt="x", backend="suno")
    with pytest.raises(ValueError, match="Unknown generate backend"):
        generate(req)


def test_dispatch_music3(monkeypatch: pytest.MonkeyPatch):
    sentinel = Path("/tmp/music3-fake.wav")

    def fake_music3(req, *, force=False):
        assert req.backend == "music3"
        return sentinel

    monkeypatch.setattr("studio_core.generate_music3.generate_music3", fake_music3)
    req = GenerateRequest(prompt="x", lyrics="[Verse]\nhi", backend="music3")
    assert generate(req) == sentinel


def test_http_writes_wav(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MUSIC3_BASE_URL", "http://127.0.0.1:19998")
    get_settings.cache_clear()
    wav = b"RIFF" + b"\x00" * 12 + b"WAVE" + b"\x00" * 8

    mock_resp = MagicMock()
    mock_resp.content = wav
    mock_resp.headers = {"content-type": "audio/wav"}
    mock_resp.raise_for_status = MagicMock()
    mock_resp.text = ""

    mock_client = MagicMock()
    mock_client.__enter__.return_value.post.return_value = mock_resp
    mock_client.__exit__.return_value = None

    req = GenerateRequest(
        prompt="acoustic pop",
        lyrics="[Verse]\nMorning light",
        duration=8.0,
        backend="music3",
    )
    with patch("studio_core.generate_music3.httpx.Client", return_value=mock_client):
        path = generate_music3(req, force=True)
    assert path.is_file()
    assert path.read_bytes().startswith(b"RIFF")
    posted = mock_client.__enter__.return_value.post.call_args
    assert posted.args[0].endswith("/v1/audio/speech")
    body = posted.kwargs["json"]
    assert body["input"].startswith("[Verse]")
    assert body["instructions"] == "acoustic pop"
    assert body["max_new_tokens"] == 200


def test_http_rejects_non_wav(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MUSIC3_BASE_URL", "http://127.0.0.1:19998")
    get_settings.cache_clear()
    mock_resp = MagicMock()
    mock_resp.content = b'{"error": "nope"}'
    mock_resp.headers = {"content-type": "application/json"}
    mock_resp.raise_for_status = MagicMock()
    mock_resp.text = '{"error": "nope"}'
    mock_client = MagicMock()
    mock_client.__enter__.return_value.post.return_value = mock_resp
    mock_client.__exit__.return_value = None
    req = GenerateRequest(prompt="x", lyrics="[Verse]\nhi", backend="music3")
    with patch("studio_core.generate_music3.httpx.Client", return_value=mock_client):
        with pytest.raises(RuntimeError, match="did not return WAV"):
            generate_music3(req, force=True)


def test_skip_existing(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MUSIC3_BASE_URL", "http://127.0.0.1:19998")
    get_settings.cache_clear()
    req = GenerateRequest(prompt="skipme", lyrics="[Verse]\nhi", backend="music3", duration=8.0)
    from studio_core.library import shared_path

    settings = get_settings()
    dest = shared_path("loops", output_name(req), settings)
    dest.write_bytes(b"RIFF existing")
    with patch("studio_core.generate_music3.httpx.Client") as client:
        path = generate_music3(req, force=False)
    assert path == dest
    client.assert_not_called()
