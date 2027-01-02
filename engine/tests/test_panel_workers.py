"""Controlled responses only. Never contact ComfyUI or load a checkpoint."""

import subprocess
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from studio_core import generate, timbre
from studio_core.api.app import create_app
from studio_core.config import get_settings
from studio_core.models import GenerateRequest, TimbreRequest


@pytest.fixture
def history(monkeypatch):
    pages = []
    views = []

    def reply(request):
        path = request.url.path
        if path == "/prompt":
            return httpx.Response(200, json={"prompt_id": "fixture"})
        if path == "/history/fixture":
            return httpx.Response(200, json={"fixture": pages.pop(0)})
        assert path == "/view"
        views.append(request.url.params["filename"])
        return httpx.Response(200, content=b"fixture")

    client = httpx.Client(transport=httpx.MockTransport(reply))
    monkeypatch.setattr(generate.httpx, "Client", lambda **kwargs: client)
    monkeypatch.setattr(generate, "_load_workflow", lambda: {})
    return pages, views


def render():
    return generate.generate_acestep(GenerateRequest(prompt="fixture"), poll_interval=0)


def test_waits_for_completion_and_ignores_image_previews(history):
    pages, views = history
    pages.extend(
        [
            {"status": {"completed": False}, "outputs": {}},
            {
                "status": {"completed": True},
                "outputs": {
                    "preview": {"images": [{"filename": "preview.png"}]},
                    "final": {"audio": [{"filename": "test.wav"}]},
                },
            },
        ]
    )
    assert render().suffix == ".wav"
    assert views == ["test.wav"]


def test_failed_history_is_not_a_timeout(history):
    pages, views = history
    pages.append({"status": {"completed": False, "status_str": "error"}, "outputs": {}})
    with pytest.raises(RuntimeError, match="failed"):
        render()
    assert views == []


def test_rejects_invalid_output_name_before_fetch(history):
    pages, views = history
    pages.append(
        {
            "status": {"completed": True},
            "outputs": {
                "final": {"audio": [{"filename": "nested/test.wav"}]},
            },
        }
    )
    with pytest.raises(ValueError):
        render()
    assert views == []


def test_timbre_api_takes_model_names_only(monkeypatch):
    with TestClient(create_app()) as client:

        def unexpected(*args, **kwargs):
            pytest.fail("Unexpected job creation")

        monkeypatch.setattr("studio_core.api.routes._make_job", unexpected)
        response = client.post(
            "/api/timbre", json={"model_name": "folder/model.ts", "input_path": "input.wav"}
        )
        assert response.status_code == 422


def test_timbre_subprocess_keeps_paths_in_arguments(monkeypatch, tmp_path):
    paths = [tmp_path / name for name in ('take "A".wav', "model.ts", "out.wav")]

    def capture(cmd, **kwargs):
        assert cmd[-3:] == [str(path) for path in paths]
        compile(cmd[cmd.index("-c") + 1], "<fixture>", "exec")
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(subprocess, "run", capture)
    timbre._render_rave_subprocess(*paths)


def test_timbre_failed_force_preserves_last_render(monkeypatch, tmp_path):
    root = get_settings().studio_shared_root / "instruments"
    root.mkdir(parents=True, exist_ok=True)
    (root / "fixture.ts").touch()
    source = tmp_path / "input.wav"
    source.touch()

    def succeed(audio, model, path):
        path.write_bytes(b"good")

    monkeypatch.setattr(timbre, "_render_rave", succeed)
    req = TimbreRequest(input_path=source, model_name="fixture")
    out = timbre.timbre_transfer(req)

    def fail(audio, model, path):
        path.write_bytes(b"partial")
        raise OSError("fixture")

    monkeypatch.setattr(timbre, "_render_rave", fail)
    with pytest.raises(OSError):
        timbre.timbre_transfer(req, force=True)
    assert out.read_bytes() == b"good"


def test_named_model_lookup_stays_in_instruments(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    Path("fixture").touch()
    with pytest.raises(FileNotFoundError):
        timbre._find_rave_model("fixture", library_only=True)


def test_completed_history_without_audio_is_not_a_timeout(history):
    pages, views = history
    pages.append({"status": {"completed": True}, "outputs": {}})
    with pytest.raises(RuntimeError, match="No audio"):
        render()
    assert not views


def test_timbre_cache_distinguishes_same_named_takes(monkeypatch, tmp_path):
    root = get_settings().studio_shared_root / "instruments"
    root.mkdir(parents=True, exist_ok=True)
    (root / "fixture.ts").touch()

    def copy(audio, model, path):
        path.write_bytes(audio.read_bytes())

    monkeypatch.setattr(timbre, "_render_rave", copy)
    outputs = []
    for take in ("first", "second"):
        source = tmp_path / take / "take.wav"
        source.parent.mkdir()
        source.write_bytes(take.encode())
        outputs.append(
            timbre.timbre_transfer(TimbreRequest(input_path=source, model_name="fixture"))
        )
    assert [p.read_bytes() for p in outputs] == [b"first", b"second"]


def test_completed_output_does_not_replace_existing_loop(history):
    pages, _ = history
    root = get_settings().studio_shared_root / "loops"
    root.mkdir(parents=True, exist_ok=True)
    previous = root / "gen_fixture_take.wav"
    previous.write_bytes(b"earlier")
    pages.append(
        {"status": {"completed": True}, "outputs": {"final": {"audio": [{"filename": "take.wav"}]}}}
    )
    result = render()
    assert previous.read_bytes() == b"earlier"
    assert result.read_bytes() == b"fixture"
