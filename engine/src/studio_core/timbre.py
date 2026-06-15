"""Timbre transfer via RAVE (or DDSP) — runs in an isolated env.

Takes input audio + a pretrained instrument model → renders the performance
in the target timbre. Output goes to instruments/ in the shared folder.
"""

import subprocess
import sys
from pathlib import Path

from studio_core.config import get_settings
from studio_core.library import add_asset, get_or_create_manifest, shared_path
from studio_core.logging import get_logger
from studio_core.models import AssetKind, TimbreRequest

logger = get_logger("timbre")


def _find_rave_model(model_name: str) -> Path:
    """Locate a pretrained RAVE model checkpoint by name.

    Searches:
      1. <SHARED_ROOT>/instruments/<model_name>.ts
      2. <SHARED_ROOT>/instruments/<model_name>/*.ts
      3. Exact path if model_name looks like a path
    """
    settings = get_settings()
    instruments_dir = settings.studio_shared_root / "instruments"

    # Direct .ts file
    ts_file = instruments_dir / f"{model_name}.ts"
    if ts_file.is_file():
        return ts_file

    # Subfolder with .ts files
    sub = instruments_dir / model_name
    if sub.is_dir():
        ts_files = list(sub.glob("*.ts"))
        if ts_files:
            return ts_files[0]

    # Exact path
    p = Path(model_name)
    if p.is_file():
        return p

    raise FileNotFoundError(
        f"RAVE model '{model_name}' not found. "
        f"Place a .ts checkpoint in {instruments_dir}/"
    )


def _render_rave(input_path: Path, model_path: Path, output_path: Path) -> None:
    """Render timbre transfer using RAVE encode→decode."""
    try:
        import torch
        model = torch.jit.load(str(model_path))
        model.eval()

        import librosa
        import soundfile as sf
        import numpy as np

        y, sr = librosa.load(str(input_path), sr=44100, mono=True)
        audio_tensor = torch.from_numpy(y).float().unsqueeze(0).unsqueeze(0)

        with torch.no_grad():
            z = model.encode(audio_tensor)
            reconstructed = model.decode(z)

        out_audio = reconstructed.squeeze().numpy()
        out_audio = out_audio / (np.abs(out_audio).max() + 1e-8)
        sf.write(str(output_path), out_audio, sr)
        logger.info("RAVE render → %s", output_path)

    except ImportError as exc:
        raise RuntimeError(
            f"RAVE dependencies not available: {exc}\n"
            "Install with: uv sync --extra timbre"
        ) from exc


def _render_rave_subprocess(input_path: Path, model_path: Path, output_path: Path) -> None:
    """Fallback: run RAVE render in a subprocess to use the isolated env."""
    import shutil
    uv = shutil.which("uv")
    engine_root = Path(__file__).resolve().parents[2]

    script = f"""
import torch, librosa, soundfile as sf, numpy as np
model = torch.jit.load("{model_path}")
model.eval()
y, sr = librosa.load("{input_path}", sr=44100, mono=True)
t = torch.from_numpy(y).float().unsqueeze(0).unsqueeze(0)
with torch.no_grad():
    z = model.encode(t)
    r = model.decode(z)
out = r.squeeze().numpy()
out = out / (np.abs(out).max() + 1e-8)
sf.write("{output_path}", out, sr)
print("ok")
"""
    if uv:
        cmd = [uv, "run", "--extra", "timbre", "python", "-c", script]
    else:
        cmd = [sys.executable, "-c", script]

    proc = subprocess.run(
        cmd,
        cwd=engine_root,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Timbre render failed: {proc.stderr[-500:]}")
    logger.info("RAVE subprocess render → %s", output_path)


def timbre_transfer(req: TimbreRequest, *, force: bool = False) -> Path:
    """Run timbre transfer: input audio × model → output in instruments/."""
    settings = get_settings()
    input_path = Path(req.input_path).resolve()

    if not input_path.is_file():
        raise FileNotFoundError(f"Input audio not found: {input_path}")

    model_path = _find_rave_model(req.model_name)
    out_name = f"timbre_{input_path.stem}_{req.model_name}.wav"
    output_path = shared_path("instruments", out_name, settings)

    if output_path.is_file() and not force:
        logger.info("Timbre output already exists: %s — skipping", output_path)
        return output_path

    # Try direct import first, fall back to subprocess
    try:
        _render_rave(input_path, model_path, output_path)
    except RuntimeError:
        logger.info("Direct RAVE import failed, trying subprocess...")
        _render_rave_subprocess(input_path, model_path, output_path)

    if req.source_id:
        manifest = get_or_create_manifest(req.source_id, settings=settings)
        manifest = add_asset(
            manifest,
            AssetKind.INSTRUMENT,
            output_path,
            meta={"model": req.model_name, "input": str(input_path)},
            settings=settings,
        )

    return output_path
