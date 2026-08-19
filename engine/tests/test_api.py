"""Tests for the FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient

from studio_core.api.app import create_app
from studio_core.config import get_settings
from studio_core.library import ensure_shared_layout, save_manifest
from studio_core.models import SourceManifest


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
