import io
import json
from zipfile import ZipFile

import numpy as np
import pytest
import soundfile as sf

from studio_core.mac_transfer import build, component_key, live_wav, verify


def test_simpler_root_and_gain(tmp_path):
    path = tmp_path / "tone.wav"
    # A3 at MIDI 57 must become C4 at MIDI 60.
    sf.write(path, 0.1 * np.sin(2 * np.pi * 220 * np.arange(44100) / 44100), 44100)
    zone = dict(id="tone", root=57, lokey=0, hikey=127, hivel=127, tune=0)
    patch = dict(name="Test", kit=None, zones=[zone], root=57)
    name, data = live_wav({"tone": {"path": path}}, patch)
    assert name.endswith("C MIDI 60.wav")
    y, sr = sf.read(io.BytesIO(data))
    assert np.argmax(abs(np.fft.rfft(y))) * sr / len(y) == pytest.approx(261.63, abs=1)
    assert max(abs(y)) == pytest.approx(0.5, abs=0.001)
    patch.update(kit="Test", pad=1)
    name, data = live_wav({"tone": {"path": path}}, patch)
    assert name == "Drum Rack/Test/01 Test.wav"
    assert sf.info(io.BytesIO(data)).frames == 44100


def test_transfer_snapshot(tmp_path, monkeypatch):
    code = io.BytesIO()
    with ZipFile(code, "w") as z:
        z.writestr("Open Sample Desk.command", "test")
    monkeypatch.setattr(
        "studio_core.mac_transfer.subprocess.check_output",
        lambda args, **kwargs: "test" if "rev-parse" in args else code.getvalue(),
    )
    shared = tmp_path / "studio-shared"
    (shared / "manifests").mkdir(parents=True)
    (shared / "demo.wav").write_bytes(b"sound")
    (shared / ".env").write_bytes(b"secret")
    (shared / "keys").mkdir()
    (shared / "keys/note.wav").write_bytes(b"note")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/MAC_LIVE.md").write_text("test")
    song = shared / "manifests/test.json"
    song.write_text(
        json.dumps(
            dict(
                original_path="/old/downloads/demo.wav",
                assets=[
                    dict(path=str(shared / "demo.wav"), kind="source"),
                    dict(path="studio-shared/keys"),
                    dict(path="studio-shared/missing.wav"),
                ],
            )
        )
    )
    archive = tmp_path / "test.zip"
    build(tmp_path, shared, archive)
    info = verify(archive)
    assert not any(".env" in s for s in info["sha256"])
    with ZipFile(archive) as z:
        doc = json.loads(z.read("Sample Desk/engine/studio-shared/manifests/test.json"))
        assert doc["original_path"] == "studio-shared/demo.wav"
        assert doc["assets"] == [
            dict(path="studio-shared/demo.wav", kind="source"),
            dict(path="studio-shared/keys"),
        ]
        assert len(json.loads(z.read("Sample Desk/Unavailable.json"))) == 1
        assert z.getinfo("Sample Desk/Open Sample Desk.command").external_attr >> 16 & 0o111
    assert len(json.loads(song.read_text())["assets"]) == 3
    assert component_key("Décay") == component_key("DE\u0301CAY")
    with pytest.raises(ValueError):
        component_key("bad:name")
