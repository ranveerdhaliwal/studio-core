"""Build a local-only, self-contained Mac handoff from a clean checkout."""

import hashlib
import io
import json
import math
import subprocess
import unicodedata
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import soundfile as sf
from scipy.signal import resample

from studio_core import acoustic
from studio_core.sample_library import sha256


def live_wav(entries, patch):
    """One ready-to-play C per instrument, or a drum hit at its recorded rate."""
    if patch["kit"]:
        note = patch["zones"][0]
        filename = f"Drum Rack/{patch['kit']}/{patch['pad']:02} {patch['name']}.wav"
        speed = 1
    else:
        # Keep the closest natural octave. Simpler plays the file unshifted at MIDI 60.
        target = round(patch["root"] / 12) * 12
        note = next(
            z for z in patch["zones"] if z["lokey"] <= target <= z["hikey"] and z["hivel"] == 127
        )
        speed = 2 ** ((target - note["root"] + note["tune"] / 100) / 12)
        filename = f"Simpler/{patch['name']} - C MIDI {target}.wav"
    y, rate = sf.read(entries[note["id"]]["path"], dtype="float32", always_2d=True)
    if speed != 1:
        y = resample(y, round(len(y) / speed), axis=0)
    peak = np.max(np.abs(y))
    if not math.isfinite(peak) or peak <= 0:
        raise ValueError(f"No usable audio for {filename}")
    # Preserve natural attacks. Fade the tail to prevent clicks on non-looped playback.
    tail = min(len(y), rate // 100)
    y[-tail:] *= np.linspace(1, 0, tail)[:, None]
    audio = io.BytesIO()
    sf.write(audio, y * (0.5 / peak), rate, format="WAV", subtype="PCM_24")
    return filename, audio.getvalue()


def files(base):
    for path in sorted(base.rglob("*")):
        rel = path.relative_to(base)
        if (
            path.is_symlink()
            or not path.is_file()
            or rel.parts[0] == "jobs"
            or any(p.startswith(".") or p == "__pycache__" for p in rel.parts)
        ):
            continue
        yield path


def component_key(path):
    if any(":" in part or len(part.encode()) > 255 for part in Path(path).parts):
        raise ValueError(f"Unsupported Mac path: {path}")
    return unicodedata.normalize("NFD", path).casefold()


def build(repo, shared, archive):
    # Only committed code, never .env or arbitrary untracked checkout files.
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    source = subprocess.check_output(["git", "archive", "--format=zip", revision], cwd=repo)
    entries = acoustic.index(shared / "sample-library")
    patches = [item for item in entries.values() if "zones" in item]
    table = {}
    names = set()
    unavailable = []
    with ZipFile(archive, "w", allowZip64=True) as out:

        def add(name, obj, executable=False):
            key = component_key(name)
            if key in names:
                raise ValueError(f"Duplicate Mac filename: {name}")
            names.add(key)
            dest = "Sample Desk/" + name
            if isinstance(obj, Path):
                before = obj.stat()
                table[name] = sha256(obj)
                out.write(obj, dest)
                if obj.stat().st_mtime_ns != before.st_mtime_ns:
                    raise ValueError(f"Changed during transfer: {obj}")
            else:
                table[name] = hashlib.sha256(obj).hexdigest()
                out.writestr(dest, obj)
            if executable:
                out.getinfo(dest).external_attr = 0o100755 << 16

        with ZipFile(io.BytesIO(source)) as code:
            for item in code.infolist():
                if not item.is_dir():
                    add(item.filename, code.read(item), item.filename.endswith(".command"))
        workspace = list(files(shared))
        included = set()
        for source_file in workspace:
            item = Path("studio-shared") / source_file.relative_to(shared)
            included.add(item)
            included.update(item.parents)
        for file in workspace:
            rel = file.relative_to(shared).as_posix()
            data = file
            if rel.startswith("manifests/") and file.suffix == ".json":
                # Resolve paths relative to engine/ even after a drive or user change.
                doc = json.loads(file.read_text())
                for row, field in [(doc, "original_path"), *((a, "path") for a in doc["assets"])]:
                    path = Path(row[field])
                    if shared.name in path.parts:
                        row[field] = (
                            "studio-shared/"
                            + Path(*path.parts[path.parts.index(shared.name) + 1 :]).as_posix()
                        )
                present = []
                for asset in doc["assets"]:
                    relpath = Path(asset["path"])
                    if relpath in included and relpath.parts[:1] == ("studio-shared",):
                        present.append(asset)
                    else:
                        unavailable.append({"manifest": rel, "asset": asset})
                doc["assets"] = present
                if Path(doc["original_path"]) not in included:
                    # Older imports retain the downloader's absolute path even
                    # though the engine has its own copy of the source.
                    local = next((a for a in present if a.get("kind") == "source"), None)
                    if local is None:
                        raise ValueError(f"No portable original recording for {rel}")
                    doc["original_path"] = local["path"]
                data = json.dumps(doc, indent=2).encode()
            add("engine/studio-shared/" + rel, data)
        if unavailable:
            add("Unavailable.json", json.dumps(unavailable, indent=2).encode())
        for file in files(repo / "review"):
            add(file.relative_to(repo).as_posix(), file)
        for patch in patches:
            name, wav = live_wav(entries, patch)
            add("Ableton/" + name, wav)
            if patch["kit"]:
                continue
            # Keep the map and its samples together so a single folder is portable.
            with ZipFile(io.BytesIO(acoustic.instrument_zip(entries, patch))) as instrument:
                for member in instrument.namelist():
                    add(f"Ableton/Multisamples/{patch['name']}/{member}", instrument.read(member))
        add("Read me first.txt", (repo / "docs/MAC_LIVE.md").read_bytes())
        out.writestr(
            "Sample Desk/Inventory.json",
            json.dumps({"revision": revision, "sounds": len(patches), "sha256": table}, indent=2),
        )
    return table


def verify(archive):
    with ZipFile(archive) as data:
        inventory = json.loads(data.read("Sample Desk/Inventory.json"))
        if len(data.infolist()) != len(inventory["sha256"]) + 1:
            raise ValueError("Incomplete inventory")
        for name, expected in inventory["sha256"].items():
            with data.open("Sample Desk/" + name) as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError(f"Corrupt entry: {name}")
    return inventory
