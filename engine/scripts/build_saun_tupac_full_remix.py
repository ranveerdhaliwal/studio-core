"""Rebuild the requested full-length remix from existing stems, without replacing takes.

Run from engine. Original Saun audio timing is preserved; only the rap is stretched.
Requires the registered male_female separation pass. No model download occurs here.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import soundfile as sf

from studio_core.library import resolve_audio

SAUN = "Saun_Di_Jhadi_-_OtaaL__Official_Video___P9bTSWB1cnc__c10d154e"
TUPAC = "Django_Unchained_OST_-__James_Brown___2Pac_-_Unchained__The_Payback_-_Untouchable___PKTaO1puZ0w__bd776eaa"
OLD = Path("/mnt/c/Users/ranve/Music/saun-di-tupac-remix")
OUT = Path("studio-shared/remixes/saun-di-tupac-full").resolve()
DESKTOP = Path("/mnt/c/Users/ranve/Music/saun-di-tupac-full-remix")
NAME = "saun-di-tupac-full-windows.mmp"
SR = 44100
BPM = 99
DROP_SOURCE = 8.5219
RAP_START = 75.0
RAP_END = 122.5  # Vocal-energy break into the later instrumental/reference section.
RAP_BPM = 92.3  # Local estimate; the reference includes breaks and tempo variation.
TICKS_PER_SECOND = BPM * 48 / 60
DROP_TICK = round(DROP_SOURCE * TICKS_PER_SECOND)


def winpath(path: Path) -> str:
    return subprocess.check_output(["wslpath", "-w", str(path)], text=True).strip().replace("\\", "/")


def build(*, force: bool = False) -> None:
    if (DESKTOP / NAME).exists() and not force:
        print(f"Existing full remix preserved: {DESKTOP / NAME}")
        return
    paths = {stem: resolve_audio(SAUN, stem=stem) for stem in ("drums", "bass", "other", "female_vocals")}
    paths["rap"] = resolve_audio(TUPAC, stem="vocals")
    clips: list[tuple[str, str, int, np.ndarray]] = []
    for stem in ("drums", "bass", "other", "female_vocals"):
        audio, sr = sf.read(paths[stem], dtype="float32", always_2d=True)
        if sr != SR:
            raise ValueError(f"Unexpected sample rate for {paths[stem]}: {sr}")
        clips.append((f"Saun - full {stem.replace('_', ' ')}", f"saun_full_{stem}.wav", 0, audio))
    frame_count = len(clips[0][3])
    if any(len(c[3]) != frame_count for c in clips):
        raise ValueError("Saun stems must retain identical full-song timing")
    (OUT / "samples").mkdir(parents=True, exist_ok=True)
    rap_duration = sf.info(paths["rap"]).duration
    warped = OUT / "samples" / ".rap-warped.wav"
    # Exact requested start through the following verse's vocal-energy break.
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(paths["rap"]), "-af",
        f"atrim=start={RAP_START}:end={RAP_END},asetpts=PTS-STARTPTS,atempo={BPM / RAP_BPM:.10f}",
        "-c:a", "pcm_f32le", str(warped),
    ], check=True)
    rap, sr = sf.read(warped, dtype="float32", always_2d=True)
    if sr != SR:
        raise ValueError("Unexpected rap sample rate")
    warped.unlink()
    # A 3ms boundary fade prevents a click without discarding the first words.
    n = round(.003 * SR)
    rap[:n] *= np.linspace(0, 1, n)[:, None]
    rap[-n:] *= np.linspace(1, 0, n)[:, None]
    clips.append(("2Pac - source 1:15 onward", "tupac_from_75s.wav", DROP_TICK, rap * .90))
    mix = np.zeros((frame_count, 2), dtype=np.float32)
    for _, _, tick, audio in clips:
        offset = round(tick / TICKS_PER_SECOND * SR)
        count = min(len(audio), frame_count - offset)
        mix[offset:offset + count] += audio[:count]
    peak = float(np.max(np.abs(mix)))
    scale = min(1., .90 / max(peak, 1e-9))
    sf.write(OUT / "preview.wav", mix * scale, SR, subtype="PCM_24")
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(OUT / "preview.wav"),
        "-codec:a", "libmp3lame", "-q:a", "2", str(OUT / "preview.mp3"),
    ], check=True)
    DESKTOP.mkdir(parents=True, exist_ok=True)
    (DESKTOP / "samples").mkdir(exist_ok=True)
    old_project = ET.parse(OLD / "saun-di-tupac-recording-windows.mmp")
    project = ET.Element("lmms-project", creator="LMMS", creatorversion="1.2.2", version="1.0", type="song")
    ET.SubElement(project, "head", bpm=str(BPM), mastervol="85", masterpitch="0",
                  timesig_numerator="4", timesig_denominator="4")
    song = ET.SubElement(project, "song")
    tracks = ET.SubElement(song, "trackcontainer", type="song", visible="1", x="5", y="5",
                          width="1120", height="390", maximized="0", minimized="0")
    for label, filename, tick, audio in clips:
        sf.write(OUT / "samples" / filename, audio * scale, SR, subtype="PCM_24")
        shutil.copy2(OUT / "samples" / filename, DESKTOP / "samples" / filename)
        track = ET.SubElement(tracks, "track", type="2", name=label, muted="0", solo="0")
        ET.SubElement(track, "sampletco", pos=str(tick), len=str(math.ceil(len(audio) / SR * TICKS_PER_SECOND)),
                      muted="0", name=label, src=winpath(DESKTOP / "samples" / filename))
    keyboard = next(t for t in old_project.iter("track") if t.get("name") == "KEYBOARD - woman sample")
    keyboard = copy.deepcopy(keyboard)
    for pattern in list(keyboard.findall("pattern")):
        keyboard.remove(pattern)
    bars = math.ceil(frame_count / SR * TICKS_PER_SECOND / 192)
    ET.SubElement(keyboard, "pattern", type="1", name="DOUBLE-CLICK TO PLAY + RECORD", pos="0",
                  len=str(bars * 192), steps=str(bars * 16), muted="0")
    shutil.copy2(OLD / "samples/playable_woman_C5.wav", OUT / "samples/playable_woman_C5.wav")
    shutil.copy2(OUT / "samples/playable_woman_C5.wav", DESKTOP / "samples/playable_woman_C5.wav")
    keyboard.find("instrumenttrack/instrument/audiofileprocessor").set(
        "src", winpath(DESKTOP / "samples/playable_woman_C5.wav"),
    )
    tracks.append(keyboard)
    ET.SubElement(song, "pianoroll", visible="1", x="5", y="410", width="1100", height="340",
                  maximized="0", minimized="0")
    ET.SubElement(song, "timeline", lp0pos="0", lp1pos=str(bars * 192), lpstate="0")
    ET.SubElement(song, "projectnotes", visible="0").text = (
        "Full Saun instrumental stems, original timing. Female vocal stem remains at original positions; "
        "male vocal stem omitted. 2Pac source begins at exactly 75s and enters at Saun's original first "
        "beat drop. Rap tempo is estimated: listen for phrasing. Double-click the keyboard pattern; "
        "use Record with song, play typing keys, Stop, Ctrl+S. Previous projects/takes are preserved."
    )
    ET.indent(project)
    ET.ElementTree(project).write(OUT / NAME, encoding="UTF-8", xml_declaration=True)
    shutil.copy2(OUT / NAME, DESKTOP / NAME)
    config = ET.parse(OLD / "lmms-windows.xml")
    config.getroot().find("paths").set("workingdir", winpath(DESKTOP / "lmms-native-workspace") + "/")
    recent = config.getroot().find("recentfiles")
    if recent is not None:
        config.getroot().remove(recent)
    config.write(DESKTOP / "lmms-windows.xml", encoding="UTF-8", xml_declaration=True)
    for folder in ("samples", "projects", "presets"):
        (DESKTOP / "lmms-native-workspace" / folder).mkdir(parents=True, exist_ok=True)
    metadata = {
        "sources": {"saun": SAUN, "tupac": TUPAC}, "bpm": BPM,
        "saun_stretch_rate": 1., "duration_seconds": frame_count / SR,
        "drop_source_seconds": DROP_SOURCE, "drop_project_tick": DROP_TICK,
        "drop_project_seconds": DROP_TICK / TICKS_PER_SECOND,
        "rap_source_start_seconds": RAP_START, "rap_source_end_seconds": RAP_END,
        "rap_reference_duration_seconds": rap_duration,
        "rap_end_strategy": "First major vocal-energy break after the verse; boundary needs user audition",
        "rap_estimated_bpm": RAP_BPM, "rap_stretch_rate": BPM / RAP_BPM,
        "rap_project_duration_seconds": len(rap) / SR,
        "female_strategy": "Male/female Roformer split; female kept at original positions, male omitted",
        "model": "bs_roformer_male_female_by_aufr33_sdr_7.2889.ckpt",
        "common_gain": scale, "preview_peak": peak * scale,
        "audition_status": "User listening required; separator labels do not certify absence of male bleed",
        "source_sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths.values()},
    }
    (OUT / "arrangement.json").write_text(json.dumps(metadata, indent=2) + "\n")
    (OUT / "README.txt").write_text(
        "Full Saun backing: 174.289s, original speed and arrangement.\n"
        "Female vocals stay at original positions via male/female separation; listen for residual bleed.\n"
        "2Pac vocal starts at source 1:15, placed at Saun's original first beat drop, 8.523s.\n"
        "Vocal cut continues to source 2:02.5, the next major vocal-energy break.\n"
        "Rap stretched at 99/92.3, pitch preserved; tempo/phrasing needs audition.\n"
        "Double-click DOUBLE-CLICK TO PLAY + RECORD. Use Piano Roll Record with song.\n"
        "Q W E R and Z X C V play notes; I plays original C5 sample pitch. Stop, Ctrl+S saves.\n"
        "Earlier projects and keyboard takes are preserved in the earlier remix folder.\n"
        f"Previews stay in the repo: {OUT / 'preview.mp3'}\n"
    )
    for filename in ("arrangement.json", "README.txt"):
        shutil.copy2(OUT / filename, DESKTOP / filename)
    print(json.dumps({"project": str(DESKTOP / NAME), **metadata}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Replace only this generated full remix")
    build(force=parser.parse_args().force)
