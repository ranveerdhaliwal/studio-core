"""Tests for the FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient

from studio_core.api.app import create_app
from studio_core.config import get_settings
from studio_core.jobs import JobStore
from studio_core.library import ensure_shared_layout, save_manifest
from studio_core.models import JobStatus, SourceManifest


@pytest.fixture()
def client() -> TestClient:
    app = create_app()
    return TestClient(app)


def test_health(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_list_sources_empty(client: TestClient):
    resp = client.get("/api/sources")
    assert resp.status_code == 200
    assert resp.json() == []


def test_get_source_not_found(client: TestClient):
    resp = client.get("/api/sources/nonexistent")
    assert resp.status_code == 404


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/sources/%2E%2E",
        "/api/sources/%2E%2E/vocals",
        "/api/sources/%2E%2E/identify",
    ],
)
def test_invalid_encoded_source_id_returns_bad_request(client: TestClient, endpoint: str):
    resp = client.get(endpoint)
    assert resp.status_code == 400
    assert resp.json() == {"detail": "Invalid source ID"}


def test_list_sources_after_create(client: TestClient):
    settings = get_settings()
    ensure_shared_layout(settings)
    save_manifest(SourceManifest(source_id="test_src"), settings)

    resp = client.get("/api/sources")
    assert resp.status_code == 200
    sources = resp.json()
    assert len(sources) == 1
    assert sources[0]["source_id"] == "test_src"


def test_get_source(client: TestClient):
    settings = get_settings()
    ensure_shared_layout(settings)
    save_manifest(SourceManifest(source_id="detail_src"), settings)

    resp = client.get("/api/sources/detail_src")
    assert resp.status_code == 200
    assert resp.json()["source_id"] == "detail_src"


def test_media_serves_only_registered_audio_inside_library(client: TestClient, tmp_path):
    from studio_core.library import add_asset
    from studio_core.models import AssetKind

    root = get_settings().studio_shared_root
    inside = root / "audio" / "mix.wav"
    inside.write_bytes(b"RIFFsample")
    manifest = add_asset(SourceManifest(source_id="mix"), AssetKind.AUDIO, inside)
    outside = tmp_path / "outside.wav"
    outside.write_bytes(b"outside")
    add_asset(manifest, AssetKind.STEM, outside)
    endpoint = "/api/sources/mix/media"
    response = client.get(endpoint, params={"asset": str(inside), "download": True})
    assert response.content == b"RIFFsample"
    assert "attachment" in response.headers["content-disposition"]
    for path in [outside, root / "unregistered.wav"]:
        assert client.get(endpoint, params={"asset": str(path)}).status_code == 404


def test_pattern_endpoint(client: TestClient):
    resp = client.post("/api/pattern", json={
        "bpm": 120,
        "bars": 1,
        "beats_per_bar": 4,
        "steps_per_beat": 4,
        "tracks": [
            {"instrument": "kick", "steps": [1, 5]},
        ],
    })
    assert resp.status_code == 200
    assert "path" in resp.json()


def test_jobs_empty(client: TestClient):
    resp = client.get("/api/jobs")
    assert resp.status_code == 200
    assert resp.json() == []


def test_job_not_found(client: TestClient):
    resp = client.get("/api/jobs/nonexistent")
    assert resp.status_code == 404


def test_job_persists_across_app_instances(client: TestClient):
    created = client.post("/api/sections", json={"source_id": "missing"})
    job_id = created.json()["job_id"]

    with TestClient(create_app()) as fresh_client:
        response = fresh_client.get(f"/api/jobs/{job_id}")

    assert response.status_code == 200
    assert response.json()["job_id"] == job_id


def test_failed_background_job_persists_error(client: TestClient):
    created = client.post("/api/sections", json={"source_id": "missing"})
    job_id = created.json()["job_id"]

    with TestClient(create_app()) as fresh_client:
        job = fresh_client.get(f"/api/jobs/{job_id}").json()

    assert job["status"] == "failed"
    assert job["error"]


def test_empty_background_error_persists_failed_status(client: TestClient, monkeypatch):
    def fail_with_empty_error(*args, **kwargs):
        raise RuntimeError()

    monkeypatch.setattr("studio_core.sections.sections", fail_with_empty_error)
    created = client.post("/api/sections", json={"source_id": "missing"})
    job_id = created.json()["job_id"]

    job = client.get(f"/api/jobs/{job_id}").json()

    assert job["status"] == "failed"
    assert job["error"] == ""


def test_vocals_report_not_found(client: TestClient):
    resp = client.get("/api/sources/nonexistent/vocals")
    assert resp.status_code == 404


def test_identify_report_not_found(client: TestClient):
    resp = client.get("/api/sources/nonexistent/identify")
    assert resp.status_code == 404


def test_sections_job_enqueue(client: TestClient):
    resp = client.post("/api/sections", json={"source_id": "missing"})
    assert resp.status_code == 200
    assert "job_id" in resp.json()


def test_identify_job_enqueue(client: TestClient):
    resp = client.post("/api/identify", json={"source_id": "missing"})
    assert resp.status_code == 200
    assert "job_id" in resp.json()


def test_separate_optimal_job_enqueue(client: TestClient):
    resp = client.post("/api/separate", json={"source_id": "missing", "optimal": True})
    assert resp.status_code == 200
    assert "job_id" in resp.json()


def test_app_creation_recovers_running_jobs(client: TestClient):
    store = JobStore(get_settings())
    job = store.create("interrupted")
    store.transition(job.job_id, JobStatus.RUNNING)

    create_app()

    recovered = store.get(job.job_id)
    assert recovered.status is JobStatus.FAILED
    assert recovered.error == "Application restarted"


def test_app_creation_prunes_terminal_history(client: TestClient, monkeypatch):
    monkeypatch.setenv("JOB_HISTORY_LIMIT", "2")
    get_settings.cache_clear()
    store = JobStore(get_settings())
    oldest = store.create("oldest")
    active = store.create("active")
    newest = store.create("newest")
    store.transition(oldest.job_id, JobStatus.RUNNING)
    store.transition(oldest.job_id, JobStatus.COMPLETED)
    store.transition(newest.job_id, JobStatus.RUNNING)
    store.transition(newest.job_id, JobStatus.FAILED, error="boom")

    create_app()

    assert store.get(oldest.job_id) is None
    assert store.get(active.job_id).status is JobStatus.PENDING
    assert store.get(newest.job_id).status is JobStatus.FAILED


@pytest.mark.parametrize("payload", [{"prompt": "   "}, {"prompt": "test", "duration": 0}])
def test_invalid_generation_does_not_enqueue(client, monkeypatch, payload):
    def unexpected(*args, **kwargs):
        pytest.fail("Invalid requests should never enqueue a job")

    monkeypatch.setattr("studio_core.api.routes._make_job", unexpected)
    assert client.post("/api/generate", json=payload).status_code == 422


@pytest.mark.parametrize("settings", [{"bpm": 0}, {"steps_per_beat": 0}, {"bars": -2}])
def test_invalid_grid_is_rejected(client, settings):
    payload = {"tracks": [{"instrument": "kick", "steps": [1]}], **settings}
    assert client.post("/api/pattern", json=payload).status_code == 422


def test_pattern_variations_preserve_previous_file(client):
    from pathlib import Path

    def create(step):
        payload = {"tracks": [{"instrument": "kick", "steps": [step]}]}
        return Path(client.post("/api/pattern", json=payload).json()["path"])

    first = create(1)
    original = first.read_bytes()
    second = create(2)
    assert first.read_bytes() == original
    assert second.read_bytes() != original


@pytest.mark.parametrize(
    "track",
    [
        {"instrument": "kick", "steps": [0]},
        {"instrument": "kick", "steps": [1], "velocity": 200},
        {"instrument": "kick", "subdivision": "unsupported"},
    ],
)
def test_invalid_pattern_never_publishes_midi(client, track):
    assert client.post("/api/pattern", json={"tracks": [track]}).status_code == 422
    assert not list((get_settings().studio_shared_root / "midi").iterdir())
