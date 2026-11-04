"""Render immutable revisions, cache clip processing and publish verified previews."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from studio_core.audio_warp import warp
from studio_core.remix.recipe import Clip, Recipe, timing

# Bump when DSP semantics or supported runtime behavior change, invalidating caches.
ENGINE_VERSION = 1


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def encoded(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def source_path(base: Path, value: str) -> Path:
    p = (base / value).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Missing remix input: {p}")
    return p


def load(path: Path) -> tuple[Recipe, Path, dict]:
    recipe = Recipe.model_validate_json(path.read_text())
    base = (path.resolve().parent / recipe.base_dir).resolve()
    inputs = {}
    for track in recipe.tracks:
        for clip in track.clips:
            refs = [(clip.source, clip.anchors[-1][0])]
            if clip.entry_reference:
                r = clip.entry_reference
                refs.append((r.source, r.start + r.exact_seconds + r.crossfade_seconds))
            for name, end in refs:
                if name not in inputs:
                    p = source_path(base, name)
                    info = sf.info(p)
                    if info.samplerate != recipe.sample_rate or info.channels not in (1, 2):
                        raise ValueError(
                            f"{p}: ingest/resample to mono/stereo {recipe.sample_rate}Hz first"
                        )
                    inputs[name] = {
                        "sha256": sha(p),
                        "frames": info.frames,
                        "sample_rate": info.samplerate,
                    }
                if round(end * recipe.sample_rate) > inputs[name]["frames"]:
                    raise ValueError(f"{name}: source trim extends past the file")
    return recipe, base, inputs


def read(base: Path, name: str, start: float, end: float, sr: int) -> np.ndarray:
    audio, rate = sf.read(
        source_path(base, name),
        start=round(start * sr),
        stop=round(end * sr),
        dtype="float32",
        always_2d=True,
    )
    if rate != sr or not len(audio) or not np.isfinite(audio).all():
        raise ValueError(f"Invalid audio: {name}")
    return np.repeat(audio, 2, axis=1) if audio.shape[1] == 1 else audio


def filters(audio: np.ndarray, expression: str, sr: int) -> np.ndarray:
    if not expression:
        return audio
    result = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "f32le",
            "-ar",
            str(sr),
            "-ac",
            "2",
            "-i",
            "pipe:0",
            "-af",
            expression,
            "-f",
            "f32le",
            "pipe:1",
        ],
        input=np.ascontiguousarray(audio, dtype="<f4").tobytes(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    output = np.frombuffer(result.stdout, dtype="<f4").reshape(-1, 2).copy()
    if output.shape != audio.shape or not np.isfinite(output).all():
        raise ValueError("Filters must preserve length, stereo channels and finite samples")
    return output


def render_clip(clip: Clip, recipe: Recipe, base: Path) -> np.ndarray:
    sr = recipe.sample_rate
    mapping, _ = timing(clip, recipe.speeds)
    first, last = mapping[0][0], mapping[-1][0]
    audio = read(base, clip.source, first, last, sr)
    if clip.reverse:
        audio = audio[::-1].copy()
    samples = np.rint([((s - first) * sr, t * sr) for s, t in mapping]).astype("uint32")
    # Pure cuts bypass the stretcher, keeping backing samples exactly intact.
    if not np.array_equal(samples[:, 0], samples[:, 1]):
        audio = warp(audio, sr, samples)
    audio = filters(audio, clip.filters, sr)
    if clip.normalize_rms is not None:
        level = float(np.sqrt(np.mean(audio.astype("float64") ** 2)))
        if level < 1e-8:
            raise ValueError("Cannot normalize a silent chop")
        audio *= clip.normalize_rms / level
    audio *= clip.gain
    fade = []
    if clip.fade_in:
        fade.append(f"afade=t=in:d={clip.fade_in}:curve=hsin")
    if clip.fade_out:
        fade.append(
            f"afade=t=out:st={len(audio) / sr - clip.fade_out}:d={clip.fade_out}:curve=hsin"
        )
    audio = filters(audio, ",".join(fade), sr)
    if clip.entry_reference:
        r = clip.entry_reference
        n = round(r.exact_seconds * sr)
        cross = round(r.crossfade_seconds * sr)
        reference = read(base, r.source, r.start, r.start + (n + cross) / sr, sr)
        if len(reference) != n + cross or len(audio) < n + cross:
            raise ValueError("Entry reference length mismatch")
        audio[:n] = reference[:n]
        w = np.linspace(0, 1, cross, dtype="float32")[:, None]
        audio[n : n + cross] = reference[n : n + cross] * (1 - w) + audio[n : n + cross] * w
    return audio


def cached_clip(clip: Clip, recipe: Recipe, base: Path, inputs: dict, cache: Path, force: bool):
    refs = [clip.source] + ([clip.entry_reference.source] if clip.entry_reference else [])
    spec = clip.model_dump(exclude={"at", "note"})
    payload = {
        "engine": ENGINE_VERSION,
        "clip": spec,
        "speed": recipe.speeds.get(clip.speed, 1),
        "sample_rate": recipe.sample_rate,
        "inputs": {k: inputs[k] for k in refs},
    }
    key = hashlib.sha256(encoded(payload)).hexdigest()
    wav = cache / f"{key}.wav"
    receipt = cache / f"{key}.json"
    if not force and wav.exists() and receipt.exists():
        try:
            expected = json.loads(receipt.read_text())
            if sha(wav) == expected["sha256"]:
                audio, rate = sf.read(wav, dtype="float32", always_2d=True)
                if (
                    rate == recipe.sample_rate
                    and audio.shape == (expected["frames"], 2)
                    and np.isfinite(audio).all()
                ):
                    return audio, True
        except (ValueError, KeyError, RuntimeError):
            pass
    audio = render_clip(clip, recipe, base)
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as temporary:
        temp = Path(temporary) / "clip.wav"
        sf.write(temp, audio, recipe.sample_rate, subtype="FLOAT")
        record = Path(temporary) / "clip.json"
        record.write_text(json.dumps({"sha256": sha(temp), "frames": len(audio)}))
        os.replace(temp, wav)
        os.replace(record, receipt)
    return audio, False


def verify_saved(output: Path, fingerprint: str) -> dict:
    receipt = json.loads((output / "verification.json").read_text())
    if receipt["fingerprint"] != fingerprint:
        raise ValueError("Render identity does not match the recipe/inputs")
    for name, digest in receipt["outputs"].items():
        # Receipts are local data, never arbitrary paths to traverse.
        path = (output / name).resolve()
        if not path.is_relative_to(output.resolve()) or not path.is_file() or sha(path) != digest:
            raise ValueError("Render is incomplete or changed; use --force to rebuild it")
    if "mix.mp3" not in receipt["outputs"] or "mix.wav" not in receipt["outputs"]:
        raise ValueError("Render receipt is missing its mixes")
    return receipt


def publish_preview(output: Path, recipe: Recipe, base: Path, fingerprint: str) -> Path:
    verify_saved(output, fingerprint)
    review = base.parent / "review"
    review.mkdir(parents=True, exist_ok=True)
    destination = review / recipe.review_name
    with tempfile.NamedTemporaryFile(
        dir=review, prefix=".remix-", suffix=".tmp", delete=False
    ) as handle:
        temp = Path(handle.name)
    try:
        shutil.copyfile(output / "mix.mp3", temp)
        os.replace(temp, destination)
    finally:
        temp.unlink(missing_ok=True)
    return destination


def render_recipe(path: Path, *, force: bool = False, publish: bool = False) -> Path:
    recipe, base, inputs = load(path)
    identity = {"engine": ENGINE_VERSION, "recipe": recipe.model_dump(), "inputs": inputs}
    fingerprint = hashlib.sha256(encoded(identity)).hexdigest()
    root = base / "studio-shared" / "remixes" / recipe.name
    output = root / "renders" / fingerprint[:16]
    if (output / "verification.json").exists() and not force:
        verify_saved(output, fingerprint)
        if publish:
            publish_preview(output, recipe, base, fingerprint)
        return output
    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg is required to render and verify the preview")
    # Keep previous renders and the review copy intact until all checks pass.
    root.mkdir(parents=True, exist_ok=True)
    frames = round(recipe.duration * recipe.sample_rate)
    estimate = frames * 2 * 3 * (len(recipe.tracks) + 1) + 16 * 1024 * 1024
    if shutil.disk_usage(root).free < estimate * 2:
        raise RuntimeError("Not enough disk space for the mix and temporary files")
    with tempfile.TemporaryDirectory(prefix=".render-", dir=root) as temporary:
        stage = Path(temporary)
        (stage / "tracks").mkdir()
        mix = np.zeros((frames, 2), dtype="float64")
        placements = []
        cache_hits = 0
        for track in recipe.tracks:
            audio = np.zeros((frames, 2), dtype="float32")
            for clip in track.clips:
                piece, hit = cached_clip(clip, recipe, base, inputs, root / "clip-cache", force)
                cache_hits += int(hit)
                mapping, start = timing(clip, recipe.speeds)
                offset = round(start * recipe.sample_rate)
                if offset < 0 or offset + len(piece) > frames:
                    raise ValueError(f"{track.name}: rendered clip does not fit the timeline")
                audio[offset : offset + len(piece)] += piece
                placements.append(
                    {
                        "track": track.name,
                        "source": clip.source,
                        "at": start,
                        "end": start + len(piece) / recipe.sample_rate,
                        "anchors": mapping,
                    }
                )
            audio *= 10 ** (track.gain_db / 20)
            if not np.isfinite(audio).all() or np.max(np.abs(audio)) >= 1:
                raise ValueError(f"{track.name} clips; lower its gain")
            target = stage / "tracks" / f"{track.name}.wav"
            sf.write(target, audio, recipe.sample_rate, subtype="PCM_24")
            mix += sf.read(target, always_2d=True)[0]
        peak = float(np.max(np.abs(mix)))
        if not np.isfinite(mix).all() or peak >= 0.98:
            raise ValueError(
                f"Mix peak {peak:.4f}; lower gains for headroom (no automatic normalization)"
            )
        sf.write(stage / "mix.wav", mix, recipe.sample_rate, subtype="PCM_24")
        residual = float(np.max(np.abs(sf.read(stage / "mix.wav", always_2d=True)[0] - mix)))
        if residual > 2**-23:
            raise ValueError("Mix does not equal the exported tracks")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(stage / "mix.wav"),
                "-codec:a",
                "libmp3lame",
                "-b:a",
                "320k",
                str(stage / "mix.mp3"),
            ],
            check=True,
        )
        decoded = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(stage / "mix.mp3"), "-f", "f32le", "pipe:1"],
            capture_output=True,
            check=True,
        )
        mp3 = np.frombuffer(decoded.stdout, dtype="<f4")
        # FFmpeg/LAME can leave a small terminal padding tail on long files.
        # Timeline WAVs remain sample-exact; permit at most one MP3 frame.
        padding = len(mp3) // 2 - frames
        if (
            len(mp3) % 2
            or abs(padding) > 1152
            or not np.isfinite(mp3).all()
            or np.max(np.abs(mp3)) >= 1
        ):
            raise ValueError("MP3 verification failed: length, nonfinite samples or clipping")
        (stage / "recipe.json").write_text(recipe.model_dump_json(indent=2) + "\n")
        (stage / "placements.json").write_text(json.dumps(placements, indent=2) + "\n")
        (stage / "START_HERE.txt").write_text(
            "Listen to mix.mp3; mix.wav is lossless.\n"
            "Import every WAV in tracks/ onto separate stereo tracks at the same timeline zero, "
            "with unity faders. Their sum reproduces mix.wav.\n"
            "This is an audio package, not a native DAW project or a verified Resolve MCP import.\n"
        )
        receipt = {
            "fingerprint": fingerprint,
            "engine_version": ENGINE_VERSION,
            "inputs": inputs,
            "duration_seconds": frames / recipe.sample_rate,
            "sample_rate": recipe.sample_rate,
            "tracks": len(recipe.tracks),
            "wav_peak": peak,
            "mp3_peak": float(np.max(np.abs(mp3))),
            "track_sum_residual": residual,
            "mp3_padding_frames": padding,
            "cache_hits": cache_hits,
            "pitch_ratio": 1.0,
            "outputs": {str(p.relative_to(stage)): sha(p) for p in stage.rglob("*") if p.is_file()},
        }
        (stage / "verification.json").write_text(json.dumps(receipt, indent=2) + "\n")
        output.mkdir(parents=True, exist_ok=True)
        # --force replaces only this renderer's known files, never unrelated data.
        for p in list(stage.rglob("*")):
            if p.is_file() and p.name != "verification.json":
                dest = output / p.relative_to(stage)
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.replace(p, dest)
        os.replace(stage / "verification.json", output / "verification.json")
    verify_saved(output, fingerprint)
    if publish:
        publish_preview(output, recipe, base, fingerprint)
    return output
