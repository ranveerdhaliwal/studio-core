"""Resolve the sibling ComfyUI install for ACE-Step generation."""

from __future__ import annotations

import os
from pathlib import Path

from studio_core.config import get_settings
from studio_core.logging import get_logger

logger = get_logger("comfyui")

# Sibling of music-app: /home/ranveer/app/ComfyUI-setup/ComfyUI
_DEFAULT_SIBLING = Path(__file__).resolve().parents[4] / "ComfyUI-setup" / "ComfyUI"
ACE_STEP_BLUEPRINT = "blueprints/Text to Audio (ACE-Step 1.5).json"


def resolve_comfyui_root() -> Path | None:
    """Return ComfyUI root if it exists on disk."""
    settings = get_settings()
    env_root = os.environ.get("COMFYUI_ROOT", "").strip()
    candidates: list[Path] = []
    if env_root:
        candidates.append(Path(env_root))
    if settings.comfyui_root and str(settings.comfyui_root) not in ("", "."):
        candidates.append(settings.comfyui_root)
    candidates.append(_DEFAULT_SIBLING)
    for p in candidates:
        if p.is_dir() and (p / "main.py").is_file():
            return p.resolve()
    return None


def ace_step_blueprint_path() -> Path | None:
    root = resolve_comfyui_root()
    if root is None:
        return None
    path = root / ACE_STEP_BLUEPRINT
    return path if path.is_file() else None


def comfyui_status() -> dict:
    """Summary for doctor / logs."""
    root = resolve_comfyui_root()
    settings = get_settings()
    blueprint = ace_step_blueprint_path()
    return {
        "root": str(root) if root else None,
        "base_url": settings.comfyui_base_url,
        "ace_step_blueprint": str(blueprint) if blueprint else None,
        "api_fixture": str(
            Path(__file__).resolve().parents[2] / "fixtures" / "acestep_workflow.api.json"
        ),
    }
