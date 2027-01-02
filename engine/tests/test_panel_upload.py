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


@pytest.mark.parametrize("data", [b"", b"invalid fixture", silence(0)])
def test_unreadable_upload_leaves_no_source_or_job(client, data):
    response = client.post("/api/ingest", files={"file": ("bad.wav", data, "audio/wav")})
    assert response.status_code == 422
    assert client.get("/api/jobs").json() == []
    assert client.get("/api/sources").json() == []
    assert not list((get_settings().studio_shared_root / "sources").iterdir())


def test_reupload_restores_missing_audio(client):
    sid = upload(client, silence(4410))
    audio = get_settings().studio_shared_root / "audio" / f"{sid}.wav"
    expected = audio.read_bytes()
    audio.unlink()
    assert upload(client, silence(4410)) == sid
    assert audio.read_bytes() == expected


@pytest.mark.parametrize("existing", [False, True])
def test_failed_conversion_never_publishes_partial_audio(client, monkeypatch, existing):
    import subprocess
    from pathlib import Path

    from studio_core.ingest import ingest

    root = get_settings().studio_shared_root
    source = root / "sources/test.wav"
    source.write_bytes(silence(4410))
    if existing:
        ingest(source, source_id="fixture")
    audio = root / "audio/fixture.wav"
    before = audio.read_bytes() if existing else None
    manifests = client.get("/api/sources").json()

    def partial(cmd, **kwargs):
        Path(cmd[-1]).write_bytes(b"partial")
        return subprocess.CompletedProcess(cmd, 1, stderr="fixture failure")

    monkeypatch.setattr(subprocess, "run", partial)
    with pytest.raises(RuntimeError):
        ingest(source, source_id="fixture", force=True)
    assert (audio.read_bytes() if audio.exists() else None) == before
    assert client.get("/api/sources").json() == manifests
    assert set(audio.parent.iterdir()) == ({audio} if existing else set())


def test_duplicate_long_name_publishes_both_manifests(client):
    name = "a" * 216 + ".wav"
    for frames in (4410, 8820):
        receipt = client.post("/api/ingest", files={"file": (name, silence(frames))}).json()
        job = client.get("/api/jobs/" + receipt["job_id"]).json()
        assert job["status"] == "completed", job["error"]
    assert len(client.get("/api/sources").json()) == 2


def test_local_ingest_preserves_uploaded_original(client, tmp_path):
    from studio_core.ingest import ingest
    from studio_core.models import AssetKind

    original = silence(4410)
    upload(client, original)
    other = tmp_path / "test.wav"
    other.write_bytes(silence(8820))
    for force in (False, True):
        local = ingest(other, force=force)
        assert local.find_assets(AssetKind.SOURCE)[0].path.read_bytes() == other.read_bytes()
        assert (get_settings().studio_shared_root / "sources/test.wav").read_bytes() == original


def test_retry_repairs_empty_normalized_wav(client):
    sid = upload(client, silence(4410))
    audio = get_settings().studio_shared_root / "audio" / f"{sid}.wav"
    expected = audio.read_bytes()
    audio.write_bytes(silence(0) + bytes(34))
    assert upload(client, silence(4410)) == sid
    assert audio.read_bytes() == expected


def test_parallel_duplicate_uploads_preserve_both_recordings(client):
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=4) as pool:
        ids = list(pool.map(lambda n: upload(client, silence(n)), [4410, 8820, 4410, 8820]))
    assert ids[:2] == ids[2:]
    assert ids[0] != ids[1]
    sources = get_settings().studio_shared_root / "sources"
    assert {p.read_bytes() for p in sources.iterdir()} == {silence(4410), silence(8820)}
