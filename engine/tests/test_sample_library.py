"""Recovery must preserve changed files and reject untrusted archive bytes/paths."""

import hashlib
import io
import zipfile

import pytest

from studio_core.sample_library import confined, install_stream, sync_library


def receipt(path, data, **extra):
    return dict(path=path, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), **extra)


def test_restore_selected_member_and_idempotence(tmp_path):
    archive = tmp_path / "pack.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("tone.wav", b"sample")
        z.writestr("not-selected.txt", b"leave in archive")
    downloads = [receipt("pack.zip", archive.read_bytes(), provider="demo", state="downloaded")]
    members = [receipt("selected/tone.wav", b"sample", archive="pack.zip", member="tone.wav")]
    result = sync_library(tmp_path, downloads, members, restore=True)
    assert result["ok"] and result["results"][1]["status"] == "restored"
    assert (tmp_path / "selected/tone.wav").read_bytes() == b"sample"
    assert not (tmp_path / "not-selected.txt").exists()
    assert all(
        x["status"] == "verified"
        for x in sync_library(tmp_path, downloads, members, restore=True)["results"]
    )


@pytest.mark.parametrize("content", [b"wrong!", b"sample extra", b"short"])
def test_bad_download_never_replaces_existing(tmp_path, content):
    target = tmp_path / "tone.wav"
    target.write_bytes(b"keep me")
    with pytest.raises(ValueError):
        install_stream(target, receipt("tone.wav", b"sample"), io.BytesIO(content))
    assert target.read_bytes() == b"keep me"
    assert list(tmp_path.iterdir()) == [target]


def test_preserve_changed_file_without_force(tmp_path):
    (tmp_path / "tone.wav").write_bytes(b"edited")
    records = [receipt("tone.wav", b"source", provider="demo", state="downloaded")]
    result = sync_library(tmp_path, records, [], restore=True)
    assert not result["ok"] and "--force" in result["results"][0]["error"]
    assert (tmp_path / "tone.wav").read_bytes() == b"edited"


@pytest.mark.parametrize("path", ["../escape", "/absolute", "C:\\escape", "..\\escape"])
def test_reject_escape(tmp_path, path):
    with pytest.raises(ValueError):
        confined(tmp_path, path)


def test_reject_symlink_escape(tmp_path):
    (tmp_path / "outside").symlink_to(tmp_path.parent, target_is_directory=True)
    with pytest.raises(ValueError):
        confined(tmp_path, "outside/other.wav")


def test_provider_filter_and_failed_downloads(tmp_path):
    rows = [
        receipt("a.wav", b"a", provider="a", state="downloaded"),
        receipt("b.wav", b"b", provider="b", state="downloaded"),
        dict(provider="a", state="failed"),
    ]
    (tmp_path / "a.wav").write_bytes(b"a")
    assert sync_library(tmp_path, rows, [], providers={"a"})["ok"]
    with pytest.raises(ValueError, match="Unknown providers"):
        sync_library(tmp_path, rows, [], providers={"typo"})
