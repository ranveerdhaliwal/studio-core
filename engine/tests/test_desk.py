"""Sample Desk exports must agree with the SLOOP editor and preserve the source."""

import io
import json
from zipfile import ZipFile

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from studio_core.api.app import create_app
from studio_core.api.desk_api import SLOT_BYTES
from studio_core.config import get_settings


@pytest.fixture()
def studio():
    client = TestClient(create_app())
    base = get_settings().studio_shared_root / "sample-library" / "free-starter"
    base.mkdir(parents=True)
    path = base / "tone.wav"
    t = np.arange(44100) / 44100
    sf.write(path, 0.5 * np.sin(2 * np.pi * 440 * t), 44100)
    (base / "catalog.json").write_text(
        json.dumps(
            [
                {
                    "name": "A4",
                    "original": path.name,
                    "kind": "Instrument",
                    "duration": 1,
                    "sha256": "sample",
                    "provider": "test",
                    "bpm": None,
                }
            ]
        )
    )
    return client, path


def test_cut_and_export(studio):
    client, path = studio
    before = path.read_bytes()
    selection = {"sample": "sample", "name": "../my tone", "start": 0.1, "end": 0.6}
    key = client.post("/api/desk/cuts", json=selection).json()["id"]
    assert "/" not in key
    assert len(client.get("/api/desk/samples").json()) == 2
    assert client.post("/api/desk/pitch", json=selection).json()["midi"] == 69
    kit = {"pads": [None] * 15 + [key], "instrument": selection, "root_note": 69}
    result = client.post("/api/desk/export/daw", json=kit)
    with ZipFile(io.BytesIO(result.content)) as archive:
        assert b"key=51" in archive.read("Akai pads.sfz")
        assert b"pitch_keycenter=69" in archive.read("Keys.sfz")
        assert b"Pads/16-MIDI-51.wav" in archive.read("Sample desk.rpp")
        assert sf.info(io.BytesIO(archive.read("Instrument.wav"))).frames == 22050
    kit["cents"] = 100
    tone = client.post("/api/desk/export/instrument", json=kit)
    assert "A4.wav" in tone.headers["Content-Disposition"]
    assert sf.info(io.BytesIO(tone.content)).duration == pytest.approx(0.472, abs=0.002)
    assert path.read_bytes() == before


def test_sloop_preserves_lanes_and_fits_slot(studio):
    client, path = studio
    before = path.read_bytes()
    kit = {"pads": ["sample"] * 15 + [None]}
    url = "/api/desk/export/sloop"
    assert client.post(url, json=kit).status_code == 422
    result = client.post(url, json={**kit, "fit": True})
    with ZipFile(io.BytesIO(result.content)) as archive:
        assert len(archive.namelist()) == 15
        assert "Desk/06 OPEN HAT.wav" in archive.namelist()
        assert "Desk/16 COWBELL.wav" not in archive.namelist()
        files = [sf.info(io.BytesIO(archive.read(name))) for name in archive.namelist()]
        assert all(f.samplerate == 22050 and f.channels == 1 for f in files)
        assert sum((f.frames + 1) // 2 for f in files) <= SLOT_BYTES
    assert path.read_bytes() == before


def test_arbitrary_paths_are_rejected(studio):
    client, path = studio
    assert client.get("/api/desk/firmware/file", params={"name": "../.env"}).status_code == 404
    for key in ["../.env", str(path)]:
        assert (
            client.post("/api/desk/cuts", json={"sample": key, "start": 0, "end": 1}).status_code
            == 404
        )
