"""Create a separate clearer, faster, layered revision from existing stem assets.

Run from engine. Leaves the first draft and original stems intact. Reuses the
installed Rubber Band wrapper and FFmpeg filters; no new models or dependencies.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess

import numpy as np
import soundfile as sf

from align_saun_tupac import warp
from build_dtmf_san_francisco import (
    BEAT, DROP, DTMF, HOOK, HOOK_END, INTRO_END, OUT, SF, SR,
    crop, fade, place, read,
)
from studio_core.library import load_manifest, resolve_asset_path, resolve_audio

REV = OUT / "04_layered_revision"
HOOK_PROJECT = INTRO_END + 64 * BEAT
# ASR identifies the repeat near 100.5s; retain its pickup before that estimate.
REPEAT_SOURCE = 100.25
REPEAT_PROJECT = HOOK_PROJECT + REPEAT_SOURCE - HOOK
OVERLAP_START = REPEAT_PROJECT + BEAT
VOCAL_FILTER = (
    "highpass=f=90,equalizer=f=320:t=q:w=0.8:g=-2.5,"
    "equalizer=f=2800:t=q:w=0.7:g=3.5,treble=g=1.5:f=5500,"
    "acompressor=threshold=0.16:ratio=2:attack=12:release=100:makeup=1.15"
)
GUITAR_FILTER = "highpass=f=180,equalizer=f=2800:t=q:w=0.8:g=-3"


def process(audio: np.ndarray, filters: str) -> np.ndarray:
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2",
         "-i", "pipe:0", "-af", filters, "-f", "f32le", "pipe:1"],
        input=np.ascontiguousarray(audio, dtype="<f4").tobytes(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
    )
    output = np.frombuffer(result.stdout, dtype="<f4").reshape(-1, 2).copy()
    if output.shape != audio.shape or not np.isfinite(output).all():
        raise ValueError("Unexpected filter output")
    return output


def load_six(stem: str) -> np.ndarray:
    manifest = load_manifest(SF)
    asset = next(a for a in manifest.assets if a.meta.get("pass") == "6stem" and a.meta.get("stem") == stem)
    y, sr = sf.read(resolve_asset_path(asset.path), dtype="float32", always_2d=True)
    if sr != SR:
        raise ValueError("Unexpected sample rate")
    return y


def retime(audio: np.ndarray, anchors: list[tuple[float, float]]) -> np.ndarray:
    source_start, source_end = anchors[0][0], anchors[-1][0]
    mapping = np.rint([((source - source_start) * SR, target * SR)
                      for source, target in anchors]).astype("uint32")
    return fade(warp(crop(audio, source_start, source_end), SR, mapping), end=.16)


def automation(audio: np.ndarray, points: list[tuple[float, float]]) -> None:
    # Small explicit level ramps avoid clicks at arrangement boundaries.
    envelope = np.interp(np.arange(len(audio)) / SR, *zip(*points)).astype("float32")
    audio *= envelope[:, None]


def write_wav(path, audio: np.ndarray) -> None:
    sf.write(path, audio, SR, subtype="PCM_24")
    # Sparse zero regions preserve exact WAV bytes and save space on WSL.
    if shutil.which("fallocate"):
        subprocess.run(["fallocate", "--dig-holes", str(path)], check=True)


def build(force: bool = False) -> None:
    if (REV / "arrangement.json").exists() and not force:
        print(f"Existing revision preserved: {REV}")
        return
    REV.mkdir(parents=True, exist_ok=True)
    (REV / "tracks").mkdir(exist_ok=True)
    duration = HOOK_PROJECT + HOOK_END - HOOK
    frames = round(duration * SR)
    tracks = {}
    edits = [(0., INTRO_END, 0.), (DROP, DROP + 4 * BEAT, INTRO_END),
             (DROP, HOOK, INTRO_END + 4 * BEAT), (HOOK, HOOK_END, HOOK_PROJECT)]
    for stem, name, level, overlap in (
        ("drums", "01_DtMF_drums", .80, .85),
        ("bass", "02_DtMF_bass", .80, .85),
        ("other_instrumental", "03_DtMF_music", .55, .60),
    ):
        audio = read(DTMF, stem)
        track = np.zeros((frames, 2), dtype="float32")
        for a, b, t in edits:
            place(track, fade(crop(audio, a, b)), t)
        automation(track, [(0, 1), (INTRO_END - .05, 1), (INTRO_END + .05, level),
                           (HOOK_PROJECT - .05, level), (HOOK_PROJECT + .05, 1),
                           (REPEAT_PROJECT - .10, 1), (REPEAT_PROJECT + .10, overlap),
                           (duration, overlap)])
        tracks[name] = track

    dtmf = read(DTMF, "vocals") + read(DTMF, "backing_vocals")
    dtmf_track = np.zeros((frames, 2), dtype="float32")
    place(dtmf_track, fade(crop(dtmf, 0, INTRO_END), end=.10), 0)
    place(dtmf_track, fade(crop(dtmf, HOOK, HOOK_END)), HOOK_PROJECT)
    automation(dtmf_track, [(0, 1), (REPEAT_PROJECT, 1), (OVERLAP_START, .90), (duration, .90)])
    tracks["04_DtMF_opening_and_hook"] = dtmf_track

    # Four sung phrases each occupy four bars. The last held vowel contracts
    # with its phrase; do not speed up playback by changing sample rate/pitch.
    verse_anchors = [(22.45, 0), (30.95, 16 * BEAT), (39.95, 32 * BEAT),
                     (48.95, 48 * BEAT), (59.40, 64 * BEAT)]
    # Continue with the next two lines, finishing before the following verse.
    overlap_anchors = [(59.65, 0), (69.25, 16 * BEAT), (78.45, 32 * BEAT)]
    clean = read(SF, "kim_full_vocals")
    vocal_track = np.zeros((frames, 2), dtype="float32")
    main_vocal = process(retime(clean, verse_anchors), VOCAL_FILTER)
    next_vocal = process(retime(clean, overlap_anchors), VOCAL_FILTER)
    place(vocal_track, main_vocal * 1.05, INTRO_END)
    place(vocal_track, next_vocal * .65, OVERLAP_START)
    tracks["05_San_Francisco_clear_vocals"] = vocal_track

    for stem, name, gain in (("guitar", "06_San_Francisco_guitar", .60),
                             ("drums", "07_San_Francisco_percussion", 1.30)):
        source = load_six(stem)
        track = np.zeros((frames, 2), dtype="float32")
        first = retime(source, verse_anchors)
        second = retime(source, overlap_anchors)
        pickup = retime(source, [(59.08, 0), (59.65, BEAT)])
        if stem == "guitar":
            first, second = process(first, GUITAR_FILTER), process(second, GUITAR_FILTER)
            pickup = process(pickup, GUITAR_FILTER)
        place(track, first * gain, INTRO_END)
        # The instruments return on the backing-singer cue, then the vocal
        # enters one beat later. Both then follow the same local tempo.
        place(track, pickup * gain * .75, REPEAT_PROJECT)
        place(track, second * gain * .75, OVERLAP_START)
        tracks[name] = track
    for track in tracks.values():
        fade(track, start=.01, end=1.0)
    mix = sum(tracks.values())
    gain = min(1., .88 / float(np.max(np.abs(mix))))
    for name, track in tracks.items():
        write_wav(REV / "tracks" / f"{name}.wav", track * gain)
    write_wav(REV / "test_remix_v2.wav", mix * gain)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(REV / "test_remix_v2.wav"),
                    "-codec:a", "libmp3lame", "-q:a", "2", str(REV / "test_remix_v2.mp3")], check=True)
    alternative = OUT / "02_San_Francisco/alternatives/kim_full_vocals.wav"
    if not alternative.exists():
        os.link(resolve_audio(SF, stem="kim_full_vocals"), alternative)
    metadata = {
        "revision": 2, "duration_seconds": frames / SR, "sample_rate": SR,
        "dtmf_beat_bpm": 60 / BEAT, "drop_project_seconds": INTRO_END,
        "hook_first_delivery_project_seconds": HOOK_PROJECT,
        "hook_repeat_source_seconds": REPEAT_SOURCE,
        "hook_repeat_project_seconds": REPEAT_PROJECT,
        "sf_next_lines_project_seconds": OVERLAP_START,
        "sf_next_lines_end_project_seconds": OVERLAP_START + len(next_vocal) / SR,
        "sf_first_verse_duration_seconds": len(main_vocal) / SR,
        "sf_first_verse_speed_ratio_vs_previous": 35.12886621315193 / (len(main_vocal) / SR),
        "sf_first_verse_anchors_source_relative_target": verse_anchors,
        "sf_next_lines_anchors_source_relative_target": overlap_anchors,
        "sf_vocal_model": "Kim_Vocal_2.onnx", "pitch_ratio": 1.0,
        "vocal_filters": VOCAL_FILTER, "guitar_filters": GUITAR_FILTER,
        "sf_vocal_gain_first_and_overlap": [1.05, .65],
        "sf_guitar_gain_first_and_overlap": [.60, .45],
        "sf_percussion_gain_first_and_overlap": [1.30, .975],
        "common_gain": gain, "peak": float(np.max(np.abs(mix * gain))),
        "backing_edits_source_start_end_project_start": edits,
        "source_vocal_sha256": hashlib.sha256(resolve_audio(SF, stem="kim_full_vocals").read_bytes()).hexdigest(),
        "audition_status": "Revised mix for listening; brightness/balance changes do not guarantee restored source detail",
    }
    (REV / "arrangement.json").write_text(json.dumps(metadata, indent=2) + "\n")
    (REV / "START_HERE.txt").write_text(
        "LAYERED REVISION 2\n\n"
        "New Kim vocal extraction, gentle presence EQ/compression, louder San Francisco voice\n"
        "and lower DtMF music underneath. Pitch preserved. First verse approximately 3.4% faster\n"
        "than revision 1; four phrases now fit sixteen bars.\n\n"
        f"0:00 opening; {INTRO_END:.2f}s beat + Scott + San Francisco guitar/percussion.\n"
        f"{HOOK_PROJECT:.2f}s Bad Bunny first hook delivery.\n"
        f"{REPEAT_PROJECT:.2f}s immediate hook repeat: San Francisco instruments return.\n"
        f"{OVERLAP_START:.2f}s next two San Francisco lines overlap at a lower level.\n\n"
        "Import all seven WAVs from tracks onto separate stereo tracks at the same timeline start.\n"
        "Unity faders recreate test_remix_v2.wav. Full original stems and the previous test remain\n"
        "in the parent package. This is an editable draft; audition the vocal separation and blend.\n"
    )
    print(json.dumps({k: v for k, v in metadata.items() if k.endswith("seconds") or k == "peak"}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true")
    build(parser.parse_args().force)
