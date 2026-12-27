"""Acoustic patches use the same physical takes in Web Audio and SFZ."""

import io
import json
from zipfile import ZipFile

from fastapi.testclient import TestClient

from studio_core import acoustic
from studio_core.api.app import create_app
from studio_core.config import get_settings
from studio_core.sample_library import sha256


def test_key_velocity_coverage():
    notes = [
        dict(root=key, layer=layer, sha256=f"{key}-{layer}", gain_db=0)
        for layer, keys in enumerate([[40, 44, 48], [40, 44]])
        for key in keys
    ]
    regions = acoustic.zones(notes)
    for velocity in (1, 79, 80, 127):
        for pitch in range(128):
            matching = [
                z
                for z in regions
                if z["lokey"] <= pitch <= z["hikey"] and z["lovel"] <= velocity <= z["hivel"]
            ]
            assert len(matching) == 1
            root = min((40, 44, 48), key=lambda x: abs(x - pitch))
            layer = int(velocity >= 80 and root <= 44)
            assert matching[0]["id"] == f"{root}-{layer}"


def test_instrument_download_and_missing_take(tmp_path, monkeypatch):
    folder = get_settings().studio_shared_root / "sample-library/acoustic"
    folder.mkdir(parents=True)
    notes = []
    for pitch in (60, 64):
        p = folder / f"{pitch}.wav"
        p.write_bytes(bytes([pitch]))
        notes.append(
            dict(
                root=pitch,
                layer=0,
                sha256=sha256(p),
                bytes=1,
                gain_db=-4,
                path=p.name,
                instrument="Guitar",
                provider="Test",
                duration=1,
            )
        )
    receipt = tmp_path / "test.json"
    receipt.write_text(
        json.dumps(dict(downloads=notes, extractions=[], sources={"Test": {"page": "example"}}))
    )
    monkeypatch.setattr(acoustic, "RECEIPT", receipt)
    client = TestClient(create_app())
    [item] = client.get("/api/desk/samples").json()
    assert "path" not in item and item["recordings"] == 2
    for z in item["zones"]:
        assert client.get("/api/desk/samples/" + z["id"]).content == bytes([z["root"]])
    url = "/api/desk/instruments/" + item["id"]
    with ZipFile(io.BytesIO(client.get(url).content)) as archive:
        assert archive.read("Guitar.sfz").count(b"<region>") == 2
        assert len([n for n in archive.namelist() if n.endswith(".wav")]) == 2
    (folder / "60.wav").write_bytes(b"x")
    assert client.get("/api/desk/samples").json() == []
    assert client.get(url).status_code == 404
    assert client.get("/api/desk/samples/" + notes[0]["sha256"]).status_code == 404
