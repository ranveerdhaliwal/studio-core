"""Make an auditable 25-key WAV/SFZ kit and MP3 auditions from a song excerpt.

Run from engine/. Wraps the existing multisample builder. No sustain or realistic
multi-velocity instrument is implied. Refuses to replace an existing kit.
"""

import argparse
import hashlib
import json
import subprocess
from importlib.metadata import version
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

from studio_core.multisample import multisample


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encode(source, target):
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(source),
            "-codec:a",
            "libmp3lame",
            "-b:a",
            "320k",
            str(target),
        ],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--start", type=float, required=True)
    parser.add_argument("--end", type=float, required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    source = args.source.resolve()
    info = sf.info(source)
    if not 0 <= args.start < args.end <= info.duration:
        raise ValueError("Invalid source bounds")
    if not args.name.replace("-", "").replace("_", "").isalnum():
        raise ValueError("Name must be a plain identifier")
    out = Path("studio-shared/instruments") / args.name
    if out.exists():
        raise FileExistsError(f"Preserving existing kit: {out}")
    raw, sr = sf.read(
        source,
        start=round(args.start * info.samplerate),
        stop=round(args.end * info.samplerate),
        always_2d=True,
    )
    mono = raw.mean(axis=1)
    f0, _, _ = librosa.pyin(mono, sr=sr, fmin=100, fmax=1500, frame_length=2048, hop_length=256)
    pitches = librosa.hz_to_midi(f0[np.isfinite(f0)])
    if not len(pitches):
        raise ValueError("No clear pitch; choose another excerpt")
    measured = float(np.median(pitches))
    root = round(measured)
    correction = root - measured
    tuned = librosa.effects.pitch_shift(y=mono, sr=sr, n_steps=correction)
    n_in = min(round(0.005 * sr), len(tuned) // 4)
    n_out = min(round(0.045 * sr), len(tuned) // 4)
    tuned[:n_in] *= np.linspace(0, 1, n_in)
    tuned[-n_out:] *= np.linspace(1, 0, n_out)
    tuned *= 0.35 / max(float(np.max(np.abs(tuned))), 1e-9)
    prep = Path("studio-shared/sample-library/song-chops") / args.name
    prep.mkdir(parents=True, exist_ok=True)
    sf.write(prep / "original-excerpt.wav", raw, sr, subtype="PCM_24")
    prepared = prep / "tuned-excerpt.wav"
    sf.write(prepared, tuned, sr, subtype="PCM_24")
    kit = multisample(
        prepared,
        source_id=args.source_id,
        root_note=librosa.midi_to_note(root),
        low=librosa.midi_to_note(root - 12),
        high=librosa.midi_to_note(root + 12),
        name=args.name,
    )
    mp3dir = out / "mp3-notes"
    mp3dir.mkdir()
    waves, checks = {}, []
    for zone in kit.zones:
        wav = out / zone.filename
        y, rate = sf.read(wav)
        if rate != sr or not np.isfinite(y).all():
            raise ValueError(f"Invalid audio: {wav}")
        peak = float(np.max(np.abs(y)))
        if not 0 < peak < 0.98:
            raise ValueError(f"Silent or clipped note: {wav}: {peak}")
        waves[zone.midi] = y
        mp3 = mp3dir / (wav.stem + ".mp3")
        encode(wav, mp3)
        checks.append(
            dict(
                midi=zone.midi,
                note=zone.note,
                wav=wav.name,
                sha256=digest(wav),
                mp3_sha256=digest(mp3),
                peak=peak,
            )
        )
    events = [(0.5, [root]), (1.3, [root])]
    t = 3.0
    for midi in range(root - 12, root + 13):
        events.append((t, [midi]))
        t += 0.45
    melody_start = t + 1
    t = melody_start
    for interval in [0, 3, 7, 10, 12, 10, 7, 3, 0, 2, 5, 7, 10, 7, 3, 0]:
        events.append((t, [root + interval]))
        t += 0.32
    chords_start = t + 0.7
    events += [
        (chords_start, [root, root + 3, root + 7]),
        (chords_start + 1, [root - 5, root, root + 3]),
    ]
    demo = np.zeros(round((chords_start + 1 + len(tuned) / sr + 1) * sr))
    for at, notes in events:
        for midi in notes:
            y = waves[midi] * (0.65 if len(notes) > 1 else 1)
            n = round(at * sr)
            demo[n : n + len(y)] += y
    if not np.isfinite(demo).all() or np.max(np.abs(demo)) >= 0.98:
        raise ValueError("Demo needs more headroom")
    wav, mp3 = out / "keyboard-demo.wav", out / "keyboard-demo.mp3"
    sf.write(wav, demo, sr, subtype="PCM_24")
    encode(wav, mp3)
    decoded = out / "mp3-check.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), str(decoded)], check=True)
    check, _ = sf.read(decoded)
    decoded.unlink()
    if not np.isfinite(check).all() or np.max(np.abs(check)) >= 1:
        raise ValueError("MP3 verification failed")
    report = dict(
        source=str(source),
        source_id=args.source_id,
        source_sha256=digest(source),
        source_start=args.start,
        source_end=args.end,
        measured_midi=measured,
        root_midi=root,
        root_note=librosa.midi_to_note(root),
        tuning_cents=correction * 100,
        sample_rate=sr,
        channels=1,
        librosa=version("librosa"),
        soundfile=version("soundfile"),
        builder_sha256=digest(Path(__file__)),
        multisample_module_sha256=digest(Path("src/studio_core/multisample.py")),
        notes=checks,
        duration=len(demo) / sr,
        sections={
            "reference": 0.5,
            "chromatic_sweep": 3,
            "melody": melody_start,
            "chords": chords_start,
        },
        wav_peak=float(np.max(np.abs(demo))),
        decoded_mp3_peak=float(np.max(np.abs(check))),
        mp3_sha256=digest(mp3),
        wav_sha256=digest(wav),
        status="rendered; musical quality awaits audition",
    )
    (out / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
    (out / "README.txt").write_text(
        f"Song-chop keyboard test: {args.name}\n"
        f"Source: {source.name}, {args.start:.3f}–{args.end:.3f} seconds.\n"
        f"Estimated root: {kit.root_note} / MIDI {root}; correction {correction * 100:.1f} cents.\n"
        f"25 notes: MIDI {root - 12}–{root + 12}. Octave labels vary between DAWs.\n"
        "Use WAVs and SFZ for playing; mp3-notes are individual listening copies.\n"
        "Load SFZ in an SFZ-compatible plugin; Ableton Simpler can use the tuned source WAV.\n"
        "Calibrate tuning to the sampler root: dragging in a WAV does not detect its pitch.\n"
        "Short percussive sample, with no sustain loop or multiple velocity layers.\n"
        f"Demo: reference 0.5s, ascending notes 3s, melody {melody_start:.2f}s, chords {chords_start:.2f}s.\n"
        f"Tuned original: {prepared.resolve()}\n"
    )
    print(json.dumps({k: v for k, v in report.items() if k != "notes"}, indent=2))


if __name__ == "__main__":
    main()
