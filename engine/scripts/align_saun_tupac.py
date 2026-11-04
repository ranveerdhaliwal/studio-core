"""Make a separate beat-aligned Windows remix using existing audio and Rubber Band.

Run from engine. Keeps saved takes and prior samples intact; --force replaces only
this generated revision. Source 75s stays at the original beat entry. Intermediate
anchors match the reference's recurring backbeats to Saun's actual backbeats.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import soundfile as sf

from studio_core.audio_warp import warp
from studio_core.library import resolve_audio

BUNDLE = Path("/mnt/c/Users/ranve/Music/saun-di-tupac-full-remix")
OUT = Path("studio-shared/remixes/saun-di-tupac-full").resolve()
TUPAC = "Django_Unchained_OST_-__James_Brown___2Pac_-_Unchained__The_Payback_-_Untouchable___PKTaO1puZ0w__bd776eaa"
SR = 44100
START, END = 75., 122.5
ENTRY = 675 / 79.2
# Measured 5ms-window percussion peaks, not invented syllable quantization.
ANCHORS = [
    (START, ENTRY),
    (90.6912, 23.65124716553288),
    (97.2290, 29.70249433106576),
    (99.8531, 32.117006802721086),
    (101.1451, 33.32426303854875),
    (102.4422, 34.5265306122449),
    (103.7492, 35.73378684807256),
    (END, 35.73378684807256 + (END - 103.7492) * .60451084 / .65250434),
]



def build(*, force: bool = False) -> None:
    destination = BUNDLE / "saun-di-tupac-tight-windows.mmp"
    if destination.exists() and not force:
        print(f"Existing aligned take preserved: {destination}")
        return
    source_path = resolve_audio(TUPAC, stem="rap_clean_vocals")
    audio, rate = sf.read(source_path, start=round(START * SR), stop=round(END * SR),
                          dtype="float32", always_2d=True)
    if rate != SR:
        raise ValueError("Unexpected input sample rate")
    mapping = np.rint([(int(round((s - START) * SR)), (t - ENTRY) * SR) for s, t in ANCHORS]).astype("uint32")
    warped = warp(audio, SR, mapping)
    n = round(.003 * SR)
    warped[:n] *= np.linspace(0, 1, n)[:, None]
    warped[-n:] *= np.linspace(1, 0, n)[:, None]
    metadata = json.loads((BUNDLE / "arrangement.json").read_text())
    gain = metadata["common_gain"] * .90
    warped *= gain
    # Keep the quieter overall level when combining with the existing backing.
    backing = sum(sf.read(BUNDLE / "samples" / filename, dtype="float32", always_2d=True)[0]
                  for filename in ("saun_full_drums.wav", "saun_full_bass.wav", "saun_full_other.wav", "saun_full_female_vocals.wav"))
    mix = backing.copy()
    offset = round(ENTRY * SR)
    mix[offset:offset + len(warped)] += warped
    peak = float(np.max(np.abs(mix)))
    if peak > .98:
        raise ValueError(f"Revision would clip: {peak}")
    sample = BUNDLE / "samples/tupac_beat_aligned.wav"
    sf.write(sample, warped, SR, subtype="PCM_24")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "samples").mkdir(parents=True, exist_ok=True)
    shutil.copy2(sample, OUT / "samples" / sample.name)
    sf.write(OUT / "preview-tight.wav", mix, SR, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(OUT / "preview-tight.wav"),
                    "-codec:a", "libmp3lame", "-q:a", "2", str(OUT / "preview-tight.mp3")], check=True)
    project = ET.parse(BUNDLE / "saun-di-tupac-full-windows.mmp")
    track = next(t for t in project.iter("track") if t.get("name", "").startswith("2Pac"))
    track.set("name", "2Pac - beat aligned, original pitch")
    clip = track.find("sampletco")
    clip.set("name", track.get("name"))
    clip.set("src", subprocess.check_output(["wslpath", "-w", str(sample)], text=True).strip().replace("\\", "/"))
    clip.set("len", str(math.ceil(len(warped) / SR * 79.2)))
    for c in project.iter("sampletco"):
        # Keep LMMS's decoded buffer rate. A hardcoded file rate may differ from
        # its live processing rate; offline A/B rendering didn't reproduce this.
        c.attrib.pop("sample_rate", None)
    project.find("song/projectnotes").text = (
        "Rap is aligned through measured backbeat anchors with Rubber Band finer engine, pitch ratio 1. "
        "Kim Vocal 2 isolation replaces Demucs for this vocal. Source cut still starts at 75s. "
        "Saun full backing/female stem and saved keyboard patterns are preserved. Audition timing and tone."
    )
    ET.indent(project)
    project.write(destination, encoding="UTF-8", xml_declaration=True)
    shutil.copy2(destination, OUT / destination.name)
    metadata.update({
        "revision": "beat-aligned", "rap_isolation_model": "Kim_Vocal_2.onnx",
        "rap_source_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
        "rap_timing_method": "Rubber Band 3.3 offline finer engine with keyframe map",
        "rap_pitch_ratio": 1., "formants_preserved": True,
        "rap_measured_backbeat_bpm": 60 / .65250434,
        "saun_measured_backbeat_bpm": 60 / .60451084,
        "preview_directory": str(OUT),
        "rap_alignment_anchors": [{"source_seconds": s, "project_seconds": t} for s, t in ANCHORS],
        "rap_project_duration_seconds": len(warped) / SR, "preview_peak": peak,
        "rap_previous_stretch_rate": metadata.pop("rap_stretch_rate"),
        "rap_alignment_note": "First acapella section stretched separately to fit next backbeat; later recurring backbeats follow actual Saun hits. Musical feel needs audition.",
    })
    (BUNDLE / "arrangement-tight.json").write_text(json.dumps(metadata, indent=2) + "\n")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "arrangement-tight.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps({"project": str(destination), "peak": peak, "anchors": ANCHORS,
                      "duration": len(warped) / SR, "pitch_ratio": 1.}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Replace only this generated alignment revision")
    build(force=parser.parse_args().force)
