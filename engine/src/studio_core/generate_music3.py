"""MiniMax Music 3 backend for `studio generate --backend music3`.

Wraps the official Diffusers ModularPipeline (isolated venv) or SGLang-Omni
HTTP (`/v1/audio/speech`). Does not import diffusers into the core engine env.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

import httpx

from studio_core.config import get_settings
from studio_core.library import add_asset, get_or_create_manifest, shared_path
from studio_core.logging import get_logger
from studio_core.models import AssetKind, GenerateRequest

logger = get_logger("generate_music3")

HF_REPO_ID = "MiniMaxAI/MiniMax-Music3"
FRAMES_PER_SECOND = 25
MAX_AUDIO_FRAMES = 9000
ENGINE_ROOT = Path(__file__).resolve().parents[2]
RUNNER_SCRIPT = ENGINE_ROOT / "scripts" / "music3_generate.py"
DEFAULT_VENV_PYTHON = ENGINE_ROOT / ".venv-music3" / "bin" / "python"
DEFAULT_LOCAL_DIR = ENGINE_ROOT / "studio-shared" / "models" / "MiniMax-Music3"


@dataclass(frozen=True)
class Music3Status:
    ready: bool
    detail: str
    via: str  # http | local | missing


def duration_to_max_new_tokens(duration_seconds: float) -> int:
    """Map seconds → SGLang max_new_tokens (25 audio frames / second, cap 9000)."""
    frames = int(round(float(duration_seconds) * FRAMES_PER_SECOND))
    return max(1, min(frames, MAX_AUDIO_FRAMES))


def output_name(req: GenerateRequest) -> str:
    slug = "".join(c if c.isalnum() or c in "-_" else "_" for c in req.prompt[:40])
    slug = slug.strip("_") or "music3"
    key = hashlib.sha256(
        f"{req.prompt}|{req.lyrics}|{req.duration}|{req.seed}".encode()
    ).hexdigest()[:12]
    return f"music3_{slug}_{key}.wav"


def resolve_music3_python(settings=None) -> Path | None:
    settings = settings or get_settings()
    if settings.music3_python:
        p = Path(settings.music3_python)
        if p.is_file():
            return p
    if DEFAULT_VENV_PYTHON.is_file():
        return DEFAULT_VENV_PYTHON
    return None


def resolve_music3_model_dir(settings=None) -> Path | None:
    """Local weights dir if present. Does not trigger a Hugging Face download."""
    settings = settings or get_settings()
    candidates: list[Path] = []
    if settings.music3_model_path:
        candidates.append(Path(settings.music3_model_path))
    candidates.append(DEFAULT_LOCAL_DIR)
    hub = Path.home() / ".cache" / "huggingface" / "hub" / "models--MiniMaxAI--MiniMax-Music3"
    if hub.is_dir():
        snaps = sorted((hub / "snapshots").glob("*"), reverse=True)
        candidates.extend(snaps)
        candidates.append(hub)
    for path in candidates:
        if _weights_look_present(path):
            return path
    return None


def _weights_look_present(path: Path) -> bool:
    if not path.is_dir():
        return False
    if (path / "model_index.json").is_file() or (path / "config.json").is_file():
        return True
    return any(path.glob("*.safetensors")) or (path / "language_model").is_dir()


def music3_status(settings=None) -> Music3Status:
    settings = settings or get_settings()
    base = (settings.music3_base_url or "").rstrip("/")
    if base:
        return Music3Status(
            ready=True,
            via="http",
            detail=f"SGLang HTTP {base} — start sgl-omni before generating (needs 2 GPUs)",
        )
    python = resolve_music3_python(settings)
    model = resolve_music3_model_dir(settings)
    if python and model:
        return Music3Status(
            ready=True,
            via="local",
            detail=f"venv {python} · weights {model}",
        )
    missing: list[str] = []
    if python is None:
        missing.append(f"venv (python {ENGINE_ROOT}/scripts/setup_music3.py)")
    if model is None:
        missing.append(
            "weights (~63 GB: hf download MiniMaxAI/MiniMax-Music3 "
            f"--local-dir {DEFAULT_LOCAL_DIR})"
        )
    return Music3Status(ready=False, via="missing", detail="; ".join(missing))


def generate_music3(req: GenerateRequest, *, force: bool = False) -> Path:
    """Generate a mixed song WAV via Music 3. Returns the path under loops/."""
    lyrics = (req.lyrics or "").strip()
    if not lyrics:
        raise ValueError(
            "Music 3 needs lyrics (section tags like [Verse]/[Chorus]) "
            "or [Instrumental]. Pass --lyrics / --lyrics-file / --instrumental."
        )

    settings = get_settings()
    out_path = shared_path("loops", output_name(req), settings)
    if out_path.is_file() and not force:
        logger.info("Music 3 output exists, skipping: %s", out_path)
        _maybe_attach(req, out_path, settings)
        return out_path

    status = music3_status(settings)
    if not status.ready:
        raise FileNotFoundError(
            f"Music 3 is not ready: {status.detail}\n"
            "See engine/src/studio_core/music3/README.md"
        )

    if status.via == "http":
        _generate_via_http(req, lyrics, out_path, settings)
    else:
        _generate_via_venv(req, lyrics, out_path, settings)

    _maybe_attach(req, out_path, settings)
    return out_path


def _maybe_attach(req: GenerateRequest, path: Path, settings) -> None:
    if not req.source_id:
        return
    manifest = get_or_create_manifest(req.source_id, settings=settings)
    add_asset(
        manifest,
        AssetKind.LOOP,
        path,
        meta={"prompt": req.prompt, "duration": req.duration, "backend": "music3"},
        settings=settings,
    )


def _generate_via_http(req: GenerateRequest, lyrics: str, out_path: Path, settings) -> None:
    base = settings.music3_base_url.rstrip("/")
    payload = {
        "model": HF_REPO_ID,
        "input": lyrics,
        "instructions": req.prompt,
        "response_format": "wav",
        "max_new_tokens": duration_to_max_new_tokens(req.duration),
        "stream": False,
    }
    if req.seed is not None:
        payload["seed"] = req.seed
    logger.info("Music 3 HTTP generate duration=%s → %s", req.duration, out_path)
    timeout = httpx.Timeout(timeout=3600.0, connect=30.0)
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(f"{base}/v1/audio/speech", json=payload)
        resp.raise_for_status()
        if resp.content[:4] != b"RIFF":
            raise RuntimeError(
                f"Music 3 HTTP did not return WAV (got {resp.headers.get('content-type')}: "
                f"{resp.text[:300]})"
            )
        out_path.write_bytes(resp.content)
    logger.info("Music 3 HTTP → %s", out_path)


def _generate_via_venv(req: GenerateRequest, lyrics: str, out_path: Path, settings) -> None:
    python = resolve_music3_python(settings)
    model = resolve_music3_model_dir(settings)
    if python is None or model is None or not RUNNER_SCRIPT.is_file():
        raise FileNotFoundError("Music 3 local runner is not set up")

    job = {
        "prompt": req.prompt,
        "lyrics": lyrics,
        "audio_duration": float(req.duration),
        "seed": req.seed,
        "model_path": str(model),
        "output": str(out_path),
        "offload": bool(settings.music3_offload),
    }
    job_path = out_path.with_suffix(".job.json")
    job_path.write_text(json.dumps(job, indent=2), encoding="utf-8")
    env = os.environ.copy()
    logger.info("Music 3 local generate via %s", python)
    try:
        proc = subprocess.run(
            [str(python), str(RUNNER_SCRIPT), str(job_path)],
            cwd=str(ENGINE_ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=3600,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError("Music 3 local generate timed out after 3600s") from exc
    if proc.returncode != 0:
        raise RuntimeError(
            f"Music 3 runner failed (exit {proc.returncode}):\n"
            f"{proc.stderr[-2000:] or proc.stdout[-2000:]}"
        )
    if not out_path.is_file():
        raise RuntimeError(f"Music 3 runner exited 0 but missing {out_path}")
    logger.info("Music 3 local → %s", out_path)
