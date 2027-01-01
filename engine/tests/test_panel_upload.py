"""Disposable upload integration checks, no models or real sources."""

import io
import wave

import pytest
from fastapi.testclient import TestClient

from studio_core.api.app import create_app
from studio_core.config import get_settings


def silence(frames):
    stream = io.BytesIO()
    with wave.open(stream, "wb") as f:
        f.setparams((1, 2, 44100, 0, "NONE", ""))
        f.writeframes(bytes(frames * 2))
    return stream.getvalue()


@pytest.fixture
def client():
    return TestClient(create_app())


def upload(client, data, *, force=False):
    response = client.post(
        "/api/ingest", params={"force": force}, files={"file": ("test.wav", data, "audio/wav")}
    )
    assert response.status_code == 200
    receipt = response.json()
    job = client.get("/api/jobs/" + receipt["job_id"]).json()
    assert job["status"] == "completed", job["error"]
    assert job["result"]["source_id"] == receipt["source_id"]
    return receipt["source_id"]


def test_retry_identical_upload(client):
    first = upload(client, silence(4410))
    assert upload(client, silence(4410)) == first
    assert len(client.get("/api/sources").json()) == 1


def test_changed_file_same_name_preserves_original(client):
    first = upload(client, silence(4410))
    other = upload(client, silence(8820))
    assert (get_settings().studio_shared_root / "sources/test.wav").read_bytes() == silence(4410)
    assert other != first
    assert upload(client, silence(8820)) == other
    assert len(client.get("/api/sources").json()) == 2


def test_force_normalizes_in_place_upload(client):
    original = upload(client, silence(4410))
    assert upload(client, silence(4410), force=True) == original


@pytest.mark.parametrize("data", [b"", b"invalid fixture"])
def test_unreadable_upload_leaves_no_source_or_job(client, data):
    response = client.post("/api/ingest", files={"file": ("bad.wav", data, "audio/wav")})
    assert response.status_code == 422
    assert client.get("/api/jobs").json() == []
    assert client.get("/api/sources").json() == []
    assert not list((get_settings().studio_shared_root / "sources").iterdir())
