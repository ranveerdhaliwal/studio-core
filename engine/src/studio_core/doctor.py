"""Readiness checks for Phase 0 — report pass/fail, do not auto-fix."""

from __future__ import annotations

import importlib
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
import httpx

from studio_core.config import get_settings
from studio_core.library import ensure_shared_layout
from studio_core.logging import get_logger

logger = get_logger("doctor")

CORE_IMPORTS = (
    "fastapi",
    "uvicorn",
    "typer",
    "pydantic",
    "pydantic_settings",
    "httpx",
    "pretty_midi",
    "librosa",
    "pydub",
)

ML_IMPORTS = (
    "audio_separator",
    "basic_pitch",
)


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


def _check_ytdlp() -> CheckResult:
    from studio_core.binpath import resolve_bin

    resolved = resolve_bin("yt-dlp")
    try:
        proc = subprocess.run(
            [resolved, "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout or "").strip()[:200]
            return CheckResult(
                name="yt-dlp available",
                passed=False,
                detail=f"{resolved} — {tail}",
            )
        version_line = (proc.stdout or proc.stderr or "").strip().splitlines()
        detail = version_line[0] if version_line else resolved
        if resolved != "yt-dlp" and not Path(resolved).is_absolute():
            detail = f"{resolved} (PATH)"
        elif Path(resolved).is_absolute():
            detail = f"{resolved} — {detail}"
        return CheckResult(name="yt-dlp available", passed=True, detail=detail)
    except Exception as exc:  # noqa: BLE001
        return CheckResult(
            name="yt-dlp available",
            passed=False,
            detail=f"{resolved} — {exc}. Run: python scripts/install_yt_dlp.py",
        )


def _check_binary(name: str) -> CheckResult:
    path = shutil.which(name)
    if path:
        try:
            proc = subprocess.run(
                [name, "-version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            version_line = (proc.stdout or proc.stderr or "").splitlines()
            detail = version_line[0] if version_line else path
        except Exception as exc:  # noqa: BLE001
            detail = f"{path} ({exc})"
        return CheckResult(name=f"{name} on PATH", passed=True, detail=detail)
    return CheckResult(name=f"{name} on PATH", passed=False, detail="not found")


def _check_uv() -> CheckResult:
    uv = shutil.which("uv")
    if not uv:
        return CheckResult(
            name="uv on PATH",
            passed=False,
            detail="not found — install from https://docs.astral.sh/uv/",
        )
    try:
        proc = subprocess.run(
            [uv, "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
        return CheckResult(name="uv on PATH", passed=True, detail=(proc.stdout or "").strip())
    except Exception as exc:  # noqa: BLE001
        return CheckResult(name="uv on PATH", passed=False, detail=str(exc))


def _check_python() -> CheckResult:
    version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    ok = sys.version_info >= (3, 11)
    return CheckResult(
        name="Python >= 3.11",
        passed=ok,
        detail=version,
    )


def _check_imports(modules: tuple[str, ...], label: str) -> list[CheckResult]:
    results: list[CheckResult] = []
    for module in modules:
        try:
            importlib.import_module(module)
            results.append(CheckResult(name=f"{label} {module}", passed=True, detail="ok"))
        except Exception as exc:  # noqa: BLE001 — import can fail many ways (ABI, missing .so)
            hint = ""
            if module in ML_IMPORTS:
                hint = " — run `uv sync --extra ml` (needs build-essential for audio-separator)"
            results.append(
                CheckResult(
                    name=f"{label} {module}",
                    passed=False,
                    detail=f"{type(exc).__name__}: {exc}{hint}",
                )
            )
    return results


def _check_core_imports() -> list[CheckResult]:
    return _check_imports(CORE_IMPORTS, "import")


def _check_comfyui() -> CheckResult:
    settings = get_settings()
    url = f"{settings.comfyui_base_url.rstrip('/')}/system_stats"
    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            data = resp.json()
        devices = data.get("devices", [])
        gpu_parts: list[str] = []
        for dev in devices:
            name = dev.get("name", "unknown")
            vram = dev.get("vram_total")
            if vram is not None:
                gpu_parts.append(f"{name} ({vram // (1024**2)} MB VRAM)")
            else:
                gpu_parts.append(name)
        detail = "; ".join(gpu_parts) if gpu_parts else str(data)
        return CheckResult(name="ComfyUI reachable", passed=True, detail=detail)
    except Exception as exc:  # noqa: BLE001
        return CheckResult(
            name="ComfyUI reachable",
            passed=False,
            detail=f"{url} — {exc}",
        )


def _separator_model_dir() -> Path | None:
    """Locate audio-separator's model storage directory."""
    candidates: list[Path] = []

    try:
        from audio_separator.separator import Separator  # type: ignore[import-untyped]

        sep = Separator()
        if hasattr(sep, "model_file_dir") and sep.model_file_dir:
            candidates.append(Path(sep.model_file_dir))
    except Exception:  # noqa: BLE001
        pass

    home = Path.home()
    candidates.extend(
        [
            home / ".audio-separator" / "models",
            home / "audio-separator" / "models",
            Path("/tmp/audio-separator-models"),
        ]
    )

    for path in candidates:
        if path.is_dir():
            return path
    return candidates[0] if candidates else None


def _check_separator_models() -> CheckResult:
    model_dir = _separator_model_dir()
    if model_dir is None:
        return CheckResult(
            name="audio-separator models",
            passed=False,
            detail="could not determine model directory",
        )

    if not model_dir.is_dir():
        return CheckResult(
            name="audio-separator models",
            passed=False,
            detail=f"directory missing: {model_dir}",
        )

    files = sorted(
        p.name for p in model_dir.iterdir() if p.is_file() and not p.name.startswith(".")
    )
    if not files:
        return CheckResult(
            name="audio-separator models",
            passed=False,
            detail=f"{model_dir} exists but no model files yet",
        )

    listing = ", ".join(files[:12])
    if len(files) > 12:
        listing += f", … (+{len(files) - 12} more)"
    return CheckResult(
        name="audio-separator models",
        passed=True,
        detail=f"{model_dir}: {listing}",
    )


def _check_shared_root() -> CheckResult:
    settings = get_settings()
    root = settings.studio_shared_root
    try:
        created = ensure_shared_layout(settings)
        test_file = root / ".write_test"
        test_file.write_text("ok", encoding="utf-8")
        test_file.unlink()
        subdirs = ", ".join(d.name for d in settings.shared_subdirs())
        extra = f" (created {len(created)} subdirs)" if created else ""
        return CheckResult(
            name="STUDIO_SHARED_ROOT writable",
            passed=True,
            detail=f"{root.resolve()} — {subdirs}{extra}",
        )
    except Exception as exc:  # noqa: BLE001
        return CheckResult(
            name="STUDIO_SHARED_ROOT writable",
            passed=False,
            detail=f"{root} — {exc}",
        )


def _check_timbre_isolated() -> CheckResult:
    """Check acids-rave import without requiring it in the core venv."""
    settings = get_settings()
    backend = settings.timbre_backend

    try:
        importlib.import_module("rave")
        return CheckResult(
            name=f"timbre backend ({backend})",
            passed=True,
            detail="rave importable in core env (consider isolated env for production)",
        )
    except ImportError:
        pass

    uv = shutil.which("uv")
    engine_root = Path(__file__).resolve().parents[2]
    if uv and engine_root.joinpath("pyproject.toml").is_file():
        try:
            proc = subprocess.run(
                [
                    uv,
                    "run",
                    "--extra",
                    "timbre",
                    "python",
                    "-c",
                    "import rave; print('ok')",
                ],
                cwd=engine_root,
                capture_output=True,
                text=True,
                timeout=120,
            )
            if proc.returncode == 0:
                return CheckResult(
                    name=f"timbre backend ({backend})",
                    passed=True,
                    detail="importable via `uv run --extra timbre`",
                )
            stderr = (proc.stderr or proc.stdout or "").strip()[:200]
            return CheckResult(
                name=f"timbre backend ({backend})",
                passed=False,
                detail=f"isolated env check failed: {stderr}",
            )
        except Exception as exc:  # noqa: BLE001
            return CheckResult(
                name=f"timbre backend ({backend})",
                passed=False,
                detail=f"isolated env check error: {exc}",
            )

    return CheckResult(
        name=f"timbre backend ({backend})",
        passed=False,
        detail="not importable; install with `uv sync --extra timbre` in engine/",
    )


def _check_torch_cuda() -> CheckResult:
    """Report whether PyTorch can see a CUDA GPU (used by audio-separator)."""
    try:
        import torch

        if torch.cuda.is_available():
            name = torch.cuda.get_device_name(0)
            return CheckResult(
                name="PyTorch CUDA (separate)",
                passed=True,
                detail=f"{name} — torch {torch.__version__}",
            )
        return CheckResult(
            name="PyTorch CUDA (separate)",
            passed=False,
            detail=f"torch {torch.__version__} — no CUDA device (CPU separation only)",
        )
    except Exception as exc:  # noqa: BLE001
        return CheckResult(
            name="PyTorch CUDA (separate)",
            passed=False,
            detail=str(exc),
        )


def _check_fixtures() -> CheckResult:
    from studio_core.comfyui_paths import ace_step_blueprint_path, resolve_comfyui_root

    fixtures = Path(__file__).resolve().parents[2] / "fixtures"
    acestep = fixtures / "acestep_workflow.api.json"
    if acestep.is_file():
        return CheckResult(
            name="ACE-Step fixture",
            passed=True,
            detail=str(acestep),
        )
    root = resolve_comfyui_root()
    blueprint = ace_step_blueprint_path()
    hint = ""
    if blueprint:
        hint = f" — export API format from {blueprint.name} in ComfyUI"
    elif root:
        hint = f" — ComfyUI at {root}"
    return CheckResult(
        name="ACE-Step fixture",
        passed=False,
        detail=f"missing {acestep}{hint}",
    )


def _check_music3() -> CheckResult:
    """Optional: isolated Music 3 venv + weights, or SGLang HTTP."""
    from studio_core.generate_music3 import music3_status

    status = music3_status()
    return CheckResult(
        name="Music 3 (optional)",
        passed=status.ready,
        detail=status.detail,
    )


def run_doctor() -> list[CheckResult]:
    """Run all Phase 0 readiness checks."""
    from studio_core.cuda_path import ensure_cuda_lib_path

    ensure_cuda_lib_path()
    checks: list[CheckResult] = [
        _check_python(),
        _check_uv(),
        _check_binary("ffmpeg"),
        _check_binary("ffprobe"),
        _check_ytdlp(),
    ]
    checks.extend(_check_core_imports())
    checks.extend(_check_imports(ML_IMPORTS, "import"))
    checks.extend(
        [
            _check_comfyui(),
            _check_separator_models(),
            _check_torch_cuda(),
            _check_shared_root(),
            _check_timbre_isolated(),
            _check_fixtures(),
            _check_music3(),
        ]
    )
    return checks


def format_report(results: list[CheckResult]) -> str:
    width = max(len(r.name) for r in results) + 2
    lines = [
        "",
        "studio-core readiness",
        "=" * (width + 12),
    ]
    passed = sum(1 for r in results if r.passed)
    for r in results:
        status = "PASS" if r.passed else "FAIL"
        lines.append(f"  {r.name:<{width}} {status}")
        lines.append(f"    {r.detail}")
    lines.append("-" * (width + 12))
    lines.append(f"  {passed}/{len(results)} checks passed")
    lines.append("")
    return "\n".join(lines)
