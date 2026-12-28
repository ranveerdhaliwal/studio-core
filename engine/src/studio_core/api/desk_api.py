"""Local sample browser, nondestructive cuts and portable sampler kits."""

from __future__ import annotations

import hashlib
import io
import json
import re
import tempfile
from pathlib import Path
from typing import Literal
from uuid import uuid4
from zipfile import ZipFile

import numpy as np
import soundfile as sf
from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from scipy.signal import resample_poly

from studio_core import acoustic
from studio_core.config import get_settings
from studio_core.library import shared_path

router = APIRouter(prefix="/desk")
RECEIPT = Path(__file__).resolve().parents[4] / "docs/research/data/fm1-releases-2026-12-26.json"
SLOOP_RATE = 22050
# SLOOP 2.8.5 editor, SMP.SLOT_SIZE minus DATA_OFF. Two IMA samples per byte.
SLOT_BYTES = 0x14000 - 512 - 64  # Include the editor's kitRoom margin.
LANES = (
    "KICK",
    "KICK 2",
    "SNARE",
    "CLAP",
    "HAT",
    "OPEN HAT",
    "PEDAL",
    "RIM",
    "SNARE 2",
    "LOW TOM",
    "HI TOM",
    "CRASH",
    "RIDE",
    "SHAKER",
    "CONGA",
    "COWBELL",
)


def root() -> Path:
    return get_settings().studio_shared_root.resolve()


def sample_index(*, include_acoustic: bool = True) -> dict[str, dict]:
    directory = root() / "sample-library"
    starter = directory / "free-starter"
    catalog = starter / "catalog.json"
    entries = acoustic.index(directory) if include_acoustic else {}
    if catalog.is_file():
        for item in json.loads(catalog.read_text(encoding="utf-8")):
            path = (starter / item["original"]).resolve()
            if not path.is_relative_to(root()) or not path.is_file():
                continue
            if path.suffix.lower() not in {".wav", ".aiff", ".aif", ".flac", ".mp3", ".ogg"}:
                continue
            key = item["sha256"]
            entries[key] = {
                "id": key,
                "path": path,
                "name": item["name"],
                "source": item["provider"],
                "kind": item["kind"],
                "duration": item["duration"],
                "bpm": item["bpm"],
            }
    for path in sorted((directory / "cuts").glob("*.wav"), key=lambda p: -p.stat().st_mtime):
        if not path.resolve().is_relative_to(root()) or path.is_symlink():
            continue
        try:
            duration = sf.info(path).duration
        except sf.LibsndfileError:
            continue
        entries[path.stem] = {
            "id": path.stem,
            "path": path,
            "name": path.stem.rsplit("--", 1)[0],
            "source": "My cuts",
            "kind": "Saved",
            "duration": duration,
            "bpm": None,
        }
    return entries


@router.get("/samples")
def samples() -> list[dict]:
    return [
        {k: v for k, v in item.items() if k != "path"}
        for item in sample_index().values()
        if not item.get("hidden")
    ]


def lookup(index: dict, key: str) -> Path:
    if key not in index:
        raise HTTPException(404, "Sample is missing. Reopen the library or replace this pad.")
    return index[key]["path"]


def wav(y: np.ndarray, rate: int) -> bytes:
    output = io.BytesIO()
    sf.write(output, y, rate, format="WAV", subtype="PCM_16")
    return output.getvalue()


@router.get("/samples/{key}")
def sample_audio(key: str, download: bool = False) -> Response:
    path = acoustic.recording(root() / "sample-library", key) or lookup(
        sample_index(include_acoustic=False), key
    )
    if not download and path.suffix.lower() in {".aiff", ".aif"}:
        return Response(wav(*sf.read(path, dtype="float32")), media_type="audio/wav")
    return FileResponse(path, filename=path.name if download else None)


@router.get("/instruments/{key}")
def download_instrument(key: str) -> Response:
    entries = sample_index()
    item = entries.get(key)
    if not item or not item.get("zones"):
        raise HTTPException(404, "Instrument is incomplete or missing.")
    return Response(
        acoustic.instrument_zip(entries, item),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{item["name"]}.zip"'},
    )


class Selection(BaseModel):
    sample: str
    source: str | None = None
    start: float = Field(ge=0, allow_inf_nan=False)
    end: float = Field(gt=0, allow_inf_nan=False)
    name: str = Field(default="Sample", max_length=100)


def selected_audio(clip: Selection, limit: float = 600) -> tuple[np.ndarray, int]:
    if clip.source:
        from studio_core.api.routes import source_audio_path

        path = source_audio_path(clip.source, clip.sample)
    else:
        path = lookup(sample_index(), clip.sample)
    try:
        with sf.SoundFile(path) as sound:
            rate = sound.samplerate
            start, end = round(clip.start * rate), min(len(sound), round(clip.end * rate))
            if end - start < 2 or end - start > rate * limit:
                raise HTTPException(422, f"Select a region up to {limit:g} seconds long.")
            sound.seek(start)
            return sound.read(end - start, dtype="float32", always_2d=True), rate
    except sf.LibsndfileError as exc:
        raise HTTPException(422, "Open the converted full-mix WAV for editing.") from exc


@router.post("/pitch")
def detect_pitch(clip: Selection) -> dict:
    from studio_core.multisample import detect_root_midi

    clip.end = min(clip.end, clip.start + 3)
    y, rate = selected_audio(clip)
    if len(y) < 0.045 * rate or np.max(np.abs(y)) < 1e-5:
        return {"midi": None}
    mono = y.mean(axis=1)
    midi, _ = detect_root_midi(mono, rate, low_note="C1")
    return {"midi": midi}


@router.post("/cuts")
def save_cut(clip: Selection) -> dict:
    y, rate = selected_audio(clip)
    name = re.sub(r"[^\w .()-]", "", clip.name).strip(". ")[:64] or "Sample"
    path = shared_path("sample-library/cuts", f"{name}--{uuid4().hex[:12]}.wav")
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as tmp:
        staged = Path(tmp.name)
    try:
        sf.write(staged, y, rate, format="WAV", subtype="PCM_24")
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)
    return {"id": path.stem}


class Kit(BaseModel):
    pads: list[str | None] = Field(min_length=16, max_length=16)
    instrument: Selection | None = None
    root_note: int = Field(default=60, ge=0, le=127)
    fit: bool = False
    cents: int = Field(default=0, ge=-100, le=100)


def tuned(kit: Kit) -> tuple[np.ndarray, int]:
    if not kit.instrument:
        raise HTTPException(422, "Choose an instrument sample first.")
    y, rate = selected_audio(kit.instrument, 60)
    if kit.cents:
        import librosa

        y = librosa.resample(y.T, orig_sr=rate, target_sr=rate * 2 ** (-kit.cents / 1200)).T
    return y, rate


def mono_sample(y: np.ndarray, rate: int) -> np.ndarray:
    mono = y.mean(axis=1)
    return resample_poly(mono, SLOOP_RATE, rate) if rate != SLOOP_RATE else mono


def fit_slot(clips: dict[int, np.ndarray], fit: bool) -> None:
    """Keep short hits intact, cap longer tails equally and fade only shortened ends."""

    def size(cap: int) -> int:
        return sum((min(len(x), cap) + 1) // 2 for x in clips.values())

    upper = max(map(len, clips.values()))
    if size(upper) <= SLOT_BYTES:
        return
    if not fit:
        raise HTTPException(422, "Over one SLOOP slot. Enable Fit tails or use shorter cuts.")
    lower = 0
    while lower + 1 < upper:
        middle = (lower + upper) // 2
        if size(middle) <= SLOT_BYTES:
            lower = middle
        else:
            upper = middle
    for lane, x in clips.items():
        if len(x) > lower:
            trimmed = x[:lower].copy()
            trimmed[-220:] *= np.linspace(1, 0, 220)
            clips[lane] = trimmed


def daw_template(archive: ZipFile, tracks: list[tuple[str, float]]) -> None:
    # Relative paths keep the project portable when its containing folder moves.
    project = ['<REAPER_PROJECT 0.1 "7.0" 0', "  TEMPO 120 4 4"]
    for index, (file, duration) in enumerate(tracks):
        project.extend(
            [
                "  <TRACK",
                f'    NAME "{Path(file).stem}"',
                f"    MUTESOLO {int(index > 0)} 0 0",
                "    <ITEM",
                "      POSITION 0",
                f"      LENGTH {duration:.9f}",
                "      <SOURCE WAVE",
                f'        FILE "{file}"',
                "      >",
                "    >",
                "  >",
            ]
        )
    archive.writestr("Sample desk.rpp", "\n".join([*project, ">"]) + "\n")


@router.post("/export/{target}")
def export_kit(target: Literal["daw", "sloop", "instrument"], kit: Kit) -> Response:
    if target == "instrument":
        clip = mono_sample(*tuned(kit))
        clips = {0: clip}
        fit_slot(clips, kit.fit)
        note = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
        label = f"{note[kit.root_note % 12]}{kit.root_note // 12 - 1}"
        return Response(
            wav(clips[0], SLOOP_RATE),
            media_type="audio/wav",
            headers={"Content-Disposition": f'attachment; filename="Tone {label}.wav"'},
        )
    index = sample_index()
    mapping = {i: lookup(index, key) for i, key in enumerate(kit.pads) if key}
    if not mapping and (target == "sloop" or not kit.instrument):
        raise HTTPException(422, "Assign a sound to a pad first.")
    if sum(sf.info(path).duration for path in mapping.values()) > 180:
        raise HTTPException(422, "Limit the pads to three minutes of audio in total.")
    output = io.BytesIO()
    with ZipFile(output, "w") as archive:
        if target == "sloop":
            sounds = {
                i: mono_sample(*sf.read(path, dtype="float32", always_2d=True))
                for i, path in mapping.items()
            }
            fit_slot(sounds, kit.fit)
            for i, sound in sounds.items():
                archive.writestr(f"Desk/{i + 1:02} {LANES[i]}.wav", wav(sound, SLOOP_RATE))
        else:
            regions, tracks = [], []
            for i, path in mapping.items():
                filename = f"Pads/{i + 1:02}-MIDI-{36 + i}.wav"
                y, rate = sf.read(path, dtype="float32")
                archive.writestr(filename, wav(y, rate))
                tracks.append((filename, len(y) / rate))
                regions.append(f"<region> key={36 + i} loop_mode=one_shot sample={filename}")
            if regions:
                archive.writestr("Akai pads.sfz", "\n".join(regions) + "\n")
            if kit.instrument:
                y, rate = tuned(kit)
                archive.writestr("Instrument.wav", wav(y, rate))
                archive.writestr(
                    "Keys.sfz",
                    f"<region> lokey=0 hikey=127 pitch_keycenter={kit.root_note} sample=Instrument.wav\n",
                )
                tracks.insert(0, ("Instrument.wav", len(y) / rate))
            daw_template(archive, tracks)
            archive.writestr("mapping.json", kit.model_dump_json(indent=2))
            archive.writestr(
                "Read me.txt",
                (
                    "Extract the whole folder first. In Live, drop the numbered WAVs onto Drum Rack "
                    "starting at MIDI 36. Leave gaps where pad numbers skip. Switch A/B for pads 9-16.\n"
                    f"Load Instrument.wav when present in Simpler Classic. Its root is MIDI {kit.root_note}. "
                    f"Set Transpose to {60 - kit.root_note:+d} semitones for C3 (MIDI 60).\n"
                    "Or open the SFZ maps in an SFZ player, one per MIDI track. "
                    "The REAPER project has one sample per track with only the first audible.\n"
                ),
            )
    return Response(
        output.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{target}-kit.zip"'},
    )


def firmware_list() -> list[dict]:
    if not RECEIPT.is_file():
        return []
    return json.loads(RECEIPT.read_text(encoding="utf-8"))["releases"]


@router.get("/starter")
def starter_kit() -> FileResponse:
    path = root() / "fm1" / "Desk-starter.zip"
    if not path.is_file() or not path.resolve().is_relative_to(root()):
        raise HTTPException(404, "Load Starter pads, enable Fit tails and download the drum ZIP.")
    return FileResponse(path, filename=path.name)


@router.get("/firmware")
def firmware() -> list[dict]:
    return firmware_list()


@router.get("/firmware/file")
def firmware_file(name: str) -> Response:
    for project in firmware_list():
        for entry in project["files"]:
            if entry["name"] != name:
                continue
            path = (root() / "fm1" / name).resolve()
            if not path.is_relative_to(root() / "fm1") or not path.is_file():
                break
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != entry["sha256"]:
                raise HTTPException(409, "File has changed since verification. Check the release.")
            return Response(
                data,
                media_type="application/octet-stream",
                headers={
                    "Content-Disposition": f'attachment; filename="{path.name}"',
                    "X-Content-Type-Options": "nosniff",
                },
            )
    raise HTTPException(404, "This release is not in the local FM-1 folder.")
