"""Export existing stems and a shortened DtMF/San Francisco manual-remix draft.

Run from engine. Requires registered coarse, fine_other and 6stem assets for both
sources. Uses the installed Rubber Band wrapper for pitch-preserving timing.
--force replaces only this generated package, never library stems or user projects.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from align_saun_tupac import warp
from studio_core.library import load_manifest, resolve_asset_path, resolve_audio
from studio_core.models import AssetKind

DTMF = "Bad_Bunny_-_DtMF__Letra___4X4uckVyk9o__99334434"
SF = "Scott_Mckenzie_-_San_Francisco__Official_HD_Video___j-447NaiBJs__6d66b132"
OUT = Path("studio-shared/remixes/dtmf-san-francisco").resolve()
SR = 44100
INTRO_END = 17.85
DROP = 50.466042318253244
BEAT = .5309644844678549
HOOK = DROP + 60 * BEAT
HOOK_END = 119.1
VERSE_START, VERSE_END = 22.45, 59.40
HOOK_PROJECT = INTRO_END + 68 * BEAT


def read(source_id: str, stem: str) -> np.ndarray:
    y, sr = sf.read(resolve_audio(source_id, stem=stem), dtype="float32", always_2d=True)
    if sr != SR or y.shape[1] != 2 or not np.isfinite(y).all():
        raise ValueError(f"Unexpected input: {source_id}/{stem}")
    return y


def crop(y: np.ndarray, start: float, end: float) -> np.ndarray:
    return y[round(start * SR):round(end * SR)].copy()


def fade(y: np.ndarray, start: float = .005, end: float = .02) -> np.ndarray:
    n, m = min(round(start * SR), len(y)), min(round(end * SR), len(y))
    if n:
        y[:n] *= np.linspace(0, 1, n, dtype="float32")[:, None]
    if m:
        y[-m:] *= np.linspace(1, 0, m, dtype="float32")[:, None]
    return y


def place(target: np.ndarray, audio: np.ndarray, seconds: float) -> None:
    start = round(seconds * SR)
    target[start:start + len(audio)] += audio


def export_sources() -> list[dict]:
    """Use hard links to immutable library assets to avoid redundant large copies."""
    inventory = []
    for sid, folder in ((DTMF, "01_DtMF"), (SF, "02_San_Francisco")):
        manifest = load_manifest(sid)
        if manifest is None:
            raise ValueError(f"Missing source {sid}")
        original = resolve_audio(sid)
        expected = sf.info(original)
        assets = manifest.find_assets(AssetKind.STEM)
        six = [a for a in assets if a.meta.get("pass") == "6stem"]
        if {a.meta["stem"] for a in six} != {"vocals", "drums", "bass", "guitar", "piano", "other"}:
            raise ValueError(f"Incomplete six-stem pass for {sid}")
        rows = [(original, "original_mix_reference.wav", {"kind": "reference"})]
        for asset in assets:
            phase, stem = asset.meta.get("pass"), asset.meta["stem"]
            subdir = {"6stem": "full_stems", "coarse": "alternatives/four_stem", "fine_other": "alternatives/refined_other"}.get(phase)
            if subdir:
                rows.append((resolve_asset_path(asset.path), f"{subdir}/{stem}.wav", asset.meta))
        for source, name, meta in rows:
            info = sf.info(source)
            if (info.frames, info.samplerate, info.channels) != (expected.frames, SR, 2):
                raise ValueError(f"Stem duration or format mismatch: {source}")
            target = OUT / folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                os.link(source, target)
            if hashlib.sha256(source.read_bytes()).digest() != hashlib.sha256(target.read_bytes()).digest():
                raise ValueError(f"Existing export differs: {target}; preserve it and choose a new package")
            inventory.append({"path": str(target.relative_to(OUT)), "source": str(source),
                              "source_id": sid, "meta": meta, "frames": info.frames,
                              "sample_rate": SR, "subtype": info.subtype,
                              "sha256": hashlib.sha256(source.read_bytes()).hexdigest()})
    return inventory


def build(force: bool = False) -> None:
    if (OUT / "arrangement.json").exists() and not force:
        print(f"Existing package preserved: {OUT}")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    inventory = export_sources()
    duration = HOOK_PROJECT + HOOK_END - HOOK
    frames = round(duration * SR)
    tracks = {}
    # Repeat the first two instrumental bars once to let the full sustained
    # San Francisco ending finish before a downbeat return to the DtMF hook.
    edits = [(0., INTRO_END, 0.), (DROP, DROP + 8 * BEAT, INTRO_END),
             (DROP, HOOK, INTRO_END + 8 * BEAT), (HOOK, HOOK_END, HOOK_PROJECT)]
    for stem, name in (("drums", "01_DtMF_drums"), ("bass", "02_DtMF_bass"),
                       ("other_instrumental", "03_DtMF_music")):
        source = read(DTMF, stem)
        track = np.zeros((frames, 2), dtype="float32")
        for start, end, destination in edits:
            piece = fade(crop(source, start, end))
            place(track, piece, destination)
        tracks[name] = track
    original_vocal = read(DTMF, "vocals") + read(DTMF, "backing_vocals")
    dtmf_vocal = np.zeros((frames, 2), dtype="float32")
    place(dtmf_vocal, fade(crop(original_vocal, 0, INTRO_END), end=.10), 0)
    place(dtmf_vocal, fade(crop(original_vocal, HOOK, HOOK_END)), HOOK_PROJECT)
    tracks["04_DtMF_opening_and_hook_vocals"] = dtmf_vocal

    # Map every eight measured source beats to DtMF's measured constant beat.
    beats = json.loads(Path("studio-shared/reports/dtmf-sf-drum-beats.json").read_text())[SF]
    verse_beats = np.array([b for b in beats if VERSE_START <= b < VERSE_END])
    offset = (verse_beats[0] - VERSE_START) * .95
    anchors = [(VERSE_START, 0.)]
    anchors.extend((float(b), offset + i * BEAT) for i, b in enumerate(verse_beats) if i % 8 == 0)
    tail_ratio = BEAT / float(np.median(np.diff(verse_beats[-8:])))
    anchors.append((VERSE_END, anchors[-1][1] + (VERSE_END - anchors[-1][0]) * tail_ratio))
    vocal = crop(read(SF, "vocals"), VERSE_START, VERSE_END)
    mapping = np.rint([((s - VERSE_START) * SR, t * SR) for s, t in anchors]).astype("uint32")
    warped = fade(warp(vocal, SR, mapping), end=.18)
    sf_track = np.zeros((frames, 2), dtype="float32")
    place(sf_track, warped * .70, INTRO_END)
    tracks["05_San_Francisco_first_verse_vocals"] = sf_track

    # Shared gain keeps relative stem balance; no clipping limiter or per-stem
    # normalization. Original full-length stem exports retain source levels.
    for audio in tracks.values():
        fade(audio, start=.01, end=1.0)
    mix = sum(tracks.values())
    gain = min(1., .88 / float(np.max(np.abs(mix))))
    track_dir = OUT / "03_test_remix_tracks"
    track_dir.mkdir(exist_ok=True)
    for name, audio in tracks.items():
        sf.write(track_dir / f"{name}.wav", audio * gain, SR, subtype="PCM_24")
    sf.write(OUT / "test_remix.wav", mix * gain, SR, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(OUT / "test_remix.wav"),
                    "-codec:a", "libmp3lame", "-q:a", "2", str(OUT / "test_remix.mp3")], check=True)
    metadata = {
        "sources": [{"url": "https://www.youtube.com/watch?v=4X4uckVyk9o", "id": DTMF},
                    {"url": "https://www.youtube.com/watch?v=j-447NaiBJs", "id": SF}],
        "duration_seconds": frames / SR, "sample_rate": SR, "beat_period_seconds": BEAT,
        "estimated_backing_bpm": 60 / BEAT, "dtmf_original_drop": DROP,
        "drop_project_seconds": INTRO_END, "dtmf_hook_source_seconds": HOOK,
        "dtmf_hook_project_seconds": HOOK_PROJECT, "dtmf_hook_source_end": HOOK_END,
        "san_francisco_source_cut": [VERSE_START, VERSE_END],
        "san_francisco_end_project": INTRO_END + len(warped) / SR,
        "san_francisco_anchors_source_to_project": [[s, INTRO_END + t] for s, t in anchors],
        "san_francisco_pitch_ratio": 1., "san_francisco_gain": .70,
        "common_gain": gain, "sample_peak": float(np.max(np.abs(mix * gain))),
        "backing_edits_source_start_end_project_start": edits,
        "audition_status": "Draft: edit points and phrase identity measured; subjective blend needs listening",
        "inventory": inventory,
    }
    (OUT / "arrangement.json").write_text(json.dumps(metadata, indent=2) + "\n")
    with (OUT / "edit_points.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["project_seconds", "cue", "source_seconds"])
        writer.writerows([[0, "DtMF original opening and wordless vocals", 0],
                          [INTRO_END, "DtMF beat and San Francisco first verse", DROP],
                          [metadata["san_francisco_end_project"], "San Francisco sustained ending finished", VERSE_END],
                          [HOOK_PROJECT, "DtMF Debi tirar mas fotos hook returns", HOOK],
                          [frames / SR, "Draft fade out", HOOK_END]])
    (OUT / "START_HERE.txt").write_text(
        "DTMF + SAN FRANCISCO — RESOLVE PRACTICE PACKAGE\n\n"
        "01_DtMF/full_stems and 02_San_Francisco/full_stems: six full-length WAVs each.\n"
        "Vocals, drums, bass, guitar, piano, other. Original speed/pitch and leading silence retained.\n"
        "Each song's stems start together at source 0. They do not automatically match the other song.\n"
        "Use separate stereo audio tracks in Resolve. Keep stems from the same song grouped while moving them.\n"
        "Fairlight allows fine timing; Elastic Wave lets you stretch timing without changing pitch.\n\n"
        "TRY THE TEST: import the five WAVs in 03_test_remix_tracks, each on its own stereo track,\n"
        "all at the same timeline start, faders at 0 dB. These reproduce test_remix.wav.\n"
        f"Opening 0–{INTRO_END:.2f}s; beat + San Francisco at {INTRO_END:.2f}s; DtMF hook at {HOOK_PROJECT:.2f}s.\n"
        "San Francisco ends after the first gentle people there line, including the sustained final word.\n"
        "One two-bar music repeat extends the beat. Vocal timing is stretched, pitch stays unchanged.\n"
        "The full stems above let you recut freely, including recovering material outside this draft.\n\n"
        "Full stems: stereo 44.1kHz PCM16 WAV, matching separator output. Test tracks/mix: PCM24 WAV.\n"
        "MP3 is only the compact listening preview. YouTube sources were lossy; WAV avoids another loss\n"
        "during editing but cannot recover original recording detail. Resolve can resample on import.\n\n"
        "ALTERNATIVES: four_stem is an alternate separation, not extra instruments to stack on full_stems.\n"
        "refined_other contains a vocal-focused split of four_stem/other; replace other with both files\n"
        "when comparing that version. Original_mix_reference is for listening, not an extra mix layer.\n"
        "Separated parts can contain bleed; guitar/piano may be quiet or include other sounds.\n"
        "Full stems share immutable library file storage; make a copy before destructive external editing.\n"
        "No Resolve project was created; this is an audio import package.\n"
    )
    print(json.dumps({"folder": str(OUT), "duration": frames / SR, "hook": HOOK_PROJECT,
                      "sf_end": metadata["san_francisco_end_project"], "peak": metadata["sample_peak"]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true")
    build(parser.parse_args().force)
