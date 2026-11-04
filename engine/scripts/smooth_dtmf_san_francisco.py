"""Apply gentle San Francisco clip fades to revision 2; preserve its timing/mix."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess

import numpy as np
import soundfile as sf

from build_dtmf_san_francisco_layered import OUT, REV, SR, process, write_wav

DEST = OUT / "05_smooth_fades"


def build(force: bool = False) -> None:
    if (DEST / "verification.json").exists() and not force:
        print(f"Existing revision preserved: {DEST}")
        return
    metadata = json.loads((REV / "arrangement.json").read_text())
    (DEST / "tracks").mkdir(parents=True, exist_ok=True)
    frames = round(metadata["duration_seconds"] * SR)
    mix = np.zeros((frames, 2), dtype="float64")
    edits = []
    unchanged = []
    for source in sorted((REV / "tracks").glob("*.wav")):
        original, rate = sf.read(source, dtype="float32", always_2d=True)
        assert rate == SR and original.shape == mix.shape
        target = DEST / "tracks" / source.name
        if "San_Francisco" not in source.name:
            shutil.copyfile(source, target)
            assert source.read_bytes() == target.read_bytes()
            unchanged.append(source.name)
        else:
            vocal = "vocals" in source.name
            fade_in, fade_out = (.30, .85) if vocal else (.80, 1.20)
            spans = [
                (metadata["drop_project_seconds"], metadata["hook_first_delivery_project_seconds"]),
                (metadata["sf_next_lines_project_seconds"] if vocal
                 else metadata["hook_repeat_project_seconds"],
                 metadata["sf_next_lines_end_project_seconds"]),
            ]
            result = original.copy()
            for start, end in spans:
                a, b = round(start * SR), round(end * SR)
                n_in, n_out = round(fade_in * SR), round(fade_out * SR)
                filters = (f"afade=t=in:ss=0:ns={n_in}:curve=hsin,"
                           f"afade=t=out:ss={b-a-n_out}:ns={n_out}:curve=hsin")
                result[a:b] = process(original[a:b], filters)
                assert np.array_equal(result[a+n_in:b-n_out], original[a+n_in:b-n_out])
                assert np.max(np.abs(result[a:b])) <= np.max(np.abs(original[a:b]))
                edits.append({"track": source.name, "start_seconds": a / SR,
                              "end_seconds": b / SR, "fade_in_seconds": fade_in,
                              "fade_out_seconds": fade_out, "curve": "hsin"})
            write_wav(target, result)
        rendered, rate = sf.read(target, always_2d=True)
        assert rate == SR and rendered.shape == mix.shape and np.isfinite(rendered).all()
        mix += rendered
    assert len(unchanged) == 4 and len(edits) == 6
    assert np.max(np.abs(mix)) < 1
    wav = DEST / "test_remix_v3.wav"
    mp3 = DEST / "test_remix_v3.mp3"
    write_wav(wav, mix)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav),
                    "-codec:a", "libmp3lame", "-q:a", "2", str(mp3)], check=True)
    decoded = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp3),
                              "-f", "f32le", "pipe:1"], capture_output=True, check=True)
    mp3_audio = np.frombuffer(decoded.stdout, dtype="<f4")
    assert np.isfinite(mp3_audio).all() and np.max(np.abs(mp3_audio)) < 1
    output, _ = sf.read(wav, always_2d=True)
    residual = float(np.max(np.abs(output - mix)))
    assert residual < 2 ** -23
    verification = {
        "duration_seconds": frames / SR, "tracks": 7, "sample_rate": SR,
        "track_sum_max_residual": residual, "wav_peak": float(np.max(np.abs(output))),
        "mp3_peak": float(np.max(np.abs(mp3_audio))), "finite_no_clipping": True,
        "dtmf_tracks_byte_identical": unchanged, "sf_clip_interiors_unchanged": True,
        "preview_sha256": hashlib.sha256(mp3.read_bytes()).hexdigest(),
        "source_preview_sha256": hashlib.sha256((REV / "test_remix_v2.mp3").read_bytes()).hexdigest(),
    }
    metadata.update(revision=3, parent_revision=str(REV.relative_to(OUT)),
                    additional_clip_fades=edits, peak=verification["wav_peak"],
                    audition_status="Smooth fade revision ready for user listening")
    (DEST / "arrangement.json").write_text(json.dumps(metadata, indent=2) + "\n")
    (DEST / "verification.json").write_text(json.dumps(verification, indent=2) + "\n")
    (DEST / "START_HERE.txt").write_text(
        "SMOOTH FADE REVISION 3\n\nListen: test_remix_v3.mp3\n"
        "San Francisco voice: 0.30s fade in, 0.85s fade out.\n"
        "San Francisco guitar/percussion: 0.80s fade in, 1.20s fade out.\n"
        "Smooth half-sine envelopes on both appearances; the returning instrument pickup\n"
        "and following phrase share one continuous envelope. Timing and pitch unchanged.\n\n"
        "For Resolve, import all seven WAVs in tracks on separate stereo tracks at\n"
        "the same timeline start, faders at 0dB. Their sum recreates test_remix_v3.wav.\n"
        "Full original stems and earlier revisions remain in the parent folder.\n"
    )
    print(json.dumps(verification, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true")
    build(parser.parse_args().force)
