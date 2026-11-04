"""Build this requested two-song LMMS sketch from existing separated sources.

Run from engine with uv run --no-sync python scripts/build_saun_tupac_remix.py.
No downloading or separation is performed here; original assets stay untouched.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

ROOT = Path("studio-shared").resolve()
OUT = ROOT / "remixes" / "saun-di-tupac"
SAUN = "Saun_Di_Jhadi_-_OtaaL__Official_Video___P9bTSWB1cnc__c10d154e"
TUPAC = "Django_Unchained_OST_-__James_Brown___2Pac_-_Unchained__The_Payback_-_Untouchable___PKTaO1puZ0w__bd776eaa"
SR = 44100
BPM = 99
SAUN_BPM = 99.384
RAP_BPM = 92.3  # Estimated locally; the reference contains tempo changes/breaks.
DROP_SOURCE = 8.5219
RAP_START, RAP_END = 70.0, 100.0
TICKS_PER_SECOND = BPM * 48 / 60
DROP_TICK = round(DROP_SOURCE / (BPM / SAUN_BPM) * TICKS_PER_SECOND)
DROP = DROP_TICK / TICKS_PER_SECOND
END = 16 * 4 * 60 / BPM


def stems(source_id: str) -> dict[str, Path]:
    manifest = json.loads((ROOT / "manifests" / f"{source_id}.json").read_text())
    return {
        a["meta"]["stem"]: Path(a["path"]).resolve()
        for a in manifest["assets"]
        if a["kind"] == "stem"
    }


def read(path: Path, start: float, end: float) -> np.ndarray:
    with sf.SoundFile(path) as stream:
        assert stream.samplerate == SR
        stream.seek(round(start * SR))
        return stream.read(round((end - start) * SR), dtype="float32", always_2d=True)


def fade(y: np.ndarray, seconds: float = 0.015) -> np.ndarray:
    y = y.copy()
    n = min(round(seconds * SR), len(y) // 2)
    y[:n] *= np.linspace(0, 1, n)[:, None]
    y[-n:] *= np.linspace(1, 0, n)[:, None]
    return y


def stretch(y: np.ndarray, rate: float, name: str) -> np.ndarray:
    raw = OUT / "samples" / f".{name}-input.wav"
    dst = OUT / "samples" / f".{name}-warped.wav"
    sf.write(raw, y, SR, subtype="FLOAT")
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"atempo={rate:.10f}",
        "-c:a", "pcm_f32le", str(dst),
    ], check=True)
    result, result_sr = sf.read(dst, dtype="float32", always_2d=True)
    assert result_sr == SR
    raw.unlink()
    dst.unlink()
    return result


def build(*, force: bool = False) -> None:
    if (OUT / "saun-di-tupac.mmp").exists() and not force:
        print(f"Existing sketch: {OUT}. Use --force to rebuild generated files.")
        return
    (OUT / "samples").mkdir(parents=True, exist_ok=True)
    saun, rap = stems(SAUN), stems(TUPAC)
    clips = []
    rate = BPM / SAUN_BPM
    for label, stem, gain in [
        ("Saun - drums", "drums", 0.64),
        ("Saun - bass", "bass", 0.75),
        ("Saun - music", "other_instrumental", 0.70),
    ]:
        audio = stretch(read(saun[stem], 0, END * rate), rate, stem)
        clips.append((label, stem + ".wav", 0, fade(audio, 0.05) * gain))

    # The woman's opening phrase is clean of the male lead. Keep that phrase,
    # then repeat it quietly as backing; a generic vocal splitter cannot reliably
    # identify every male/female overlap in this song.
    female = read(saun["vocals"], 0, 8.30)
    clips.append(("Woman - original intro", "woman_intro.wav", 0,
                  fade(stretch(female, rate, "woman_intro")) * 0.90))
    vocal = stretch(read(rap["vocals"], RAP_START, RAP_END), BPM / RAP_BPM, "tupac")
    clips.append(("Tupac - from 1m10s", "tupac_70s.wav", DROP_TICK, fade(vocal, 0.06) * 0.90))
    hook_tick = 12 * 192
    backing = stretch(read(saun["vocals"], 2.60, 8.25), rate, "woman_backing")
    clips.append(("Woman - backing repeat", "woman_backing.wav", hook_tick, fade(backing) * 0.32))

    mix = np.zeros((round(END * SR), 2), dtype=np.float32)
    for _, _, tick, audio in clips:
        start = round(tick / TICKS_PER_SECOND * SR)
        count = min(len(audio), len(mix) - start)
        mix[start:start + count] += audio[:count]
    peak = float(np.max(np.abs(mix)))
    scale = min(1.0, 0.90 / peak)
    sf.write(OUT / "preview.wav", mix * scale, SR, subtype="PCM_24")
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(OUT / "preview.wav"),
        "-codec:a", "libmp3lame", "-q:a", "2", str(OUT / "preview.mp3"),
    ], check=True)

    # A short woman's syllable, tuned to C5 (I on LMMS 1.2.2's typing keyboard).
    chop = read(saun["vocals"], 3.20, 3.65).mean(axis=1)
    f0, _, _ = librosa.pyin(chop, fmin=250, fmax=1000, sr=SR)
    voiced = f0[np.isfinite(f0)]
    if not len(voiced):
        raise ValueError("No reliable root detected in selected syllable")
    detected_midi = float(librosa.hz_to_midi(np.median(voiced)))
    tuned = librosa.effects.pitch_shift(y=chop, sr=SR, n_steps=72 - detected_midi)
    tuned = fade(np.column_stack([tuned, tuned]))
    tuned *= 0.7 / max(float(np.max(np.abs(tuned))), 1e-6)
    sf.write(OUT / "samples" / "playable_woman_C5.wav", tuned, SR, subtype="PCM_24")

    project = ET.Element("lmms-project", creator="LMMS", creatorversion="1.2.2", version="1.0", type="song")
    ET.SubElement(project, "head", bpm=str(BPM), mastervol="85", masterpitch="0",
                  timesig_numerator="4", timesig_denominator="4")
    song = ET.SubElement(project, "song")
    tracks = ET.SubElement(song, "trackcontainer", type="song", visible="1", x="5", y="5",
                          width="1120", height="390", maximized="0", minimized="0")
    for label, filename, tick, audio in clips:
        sf.write(OUT / "samples" / filename, audio * scale, SR, subtype="PCM_24")
        track = ET.SubElement(tracks, "track", type="2", name=label, muted="0", solo="0")
        ET.SubElement(track, "sampletco", pos=str(tick), len=str(math.ceil(len(audio) / SR * TICKS_PER_SECOND)),
                      muted="0", name=label, src=f"samples/{filename}", sample_rate=str(SR))

    track = ET.SubElement(tracks, "track", type="0", name="PLAY + RECORD - woman's sample", muted="0", solo="0")
    instrument = ET.SubElement(track, "instrumenttrack", pan="0", fxch="0", pitch="0", pitchrange="1",
                               basenote="60", vol="45", usemasterpitch="1")
    plugin = ET.SubElement(instrument, "instrument", name="audiofileprocessor")
    ET.SubElement(plugin, "audiofileprocessor", src="samples/playable_woman_C5.wav", amp="100",
                  reversed="0", looped="0", eframe="1", sframe="0", stutter="0")
    ET.SubElement(instrument, "fxchain", enabled="0", numofeffects="0")
    ET.SubElement(track, "pattern", type="1", name="Record your keys here", pos="0", len="3072", steps="256", muted="0")
    ET.SubElement(song, "pianoroll", visible="0", x="5", y="410", width="1080", height="370", maximized="0", minimized="0")
    notes = ET.SubElement(song, "projectnotes", visible="0")
    notes.text = (
        "Two-song sketch at 99 BPM. Tupac source 70.0-100.0s enters with the first drum drop. "
        "Male lead omitted; woman's clean opening hook retained and repeated as backing. "
        "Estimated rap tempo 92.3 BPM: listen and adjust phrasing if needed. "
        "Double-click Record your keys here. Z X C V B N M / Q W E R T Y U play notes. "
        "Use Piano Roll's record-with-song button, then Stop. This records note events."
    )
    ET.SubElement(song, "timeline", lp0pos="0", lp1pos="3072", lpstate="0")
    ET.indent(project)
    ET.ElementTree(project).write(OUT / "saun-di-tupac.mmp", encoding="UTF-8", xml_declaration=True)
    metadata = {
        "sources": {"saun": SAUN, "tupac": TUPAC},
        "bpm": BPM, "saun_estimated_bpm": SAUN_BPM, "rap_estimated_bpm": RAP_BPM,
        "drop_source_seconds": DROP_SOURCE, "drop_project_tick": DROP_TICK, "drop_project_seconds": DROP,
        "rap_source_start_seconds": RAP_START, "rap_source_end_seconds": RAP_END,
        "rap_stretch_rate": BPM / RAP_BPM, "duration_seconds": END,
        "sample_source_start_seconds": 3.20, "sample_source_end_seconds": 3.65,
        "sample_detected_midi": detected_midi, "sample_tuned_midi": 72,
        "common_gain": scale, "preview_peak": peak * scale,
        "female_strategy": "Clean opening vocal phrase retained and repeated; original overlapping backing not fully recovered",
        "audition_status": "Not perceptually auditioned by the agent; user listening required",
        "source_sha256": {
            str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [saun["vocals"], saun["drums"], saun["bass"], saun["other_instrumental"], rap["vocals"]]
        },
    }
    (OUT / "arrangement.json").write_text(json.dumps(metadata, indent=2) + "\n")
    (OUT / "README.txt").write_text(
        "Open saun-di-tupac.mmp in LMMS, launching with this folder as the working directory.\n"
        "Preview: preview.mp3. Individual tracks are editable; original source files are untouched.\n"
        "Double-click 'Record your keys here' on the PLAY + RECORD track.\n"
        "Z X C V B N M are lower white notes; Q W E R T Y U are upper white notes.\n"
        "Q plays C4; I plays the sample's tuned C5 pitch. Black notes: S D G H J and 2 3 5 6 7.\n"
        "Click Record with song in Piano Roll, play keys, and click Stop to finish.\n"
        "Female vocal treatment: original opening retained, then reused quietly as backing.\n"
        "A separator did not cleanly recover all overlapping female backing without male bleed.\n"
        "Rap begins at the user's exact source timestamp 70.0s; its 92.3 BPM estimate needs listening.\n"
    )
    print(json.dumps({"output": str(OUT), **{k: v for k, v in metadata.items() if k != "source_sha256"}}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Rebuild the generated sketch")
    build(force=parser.parse_args().force)
