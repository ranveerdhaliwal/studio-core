"""Tests for sibling ComfyUI path resolution."""

from pathlib import Path

from studio_core.comfyui_paths import (
    ACE_STEP_BLUEPRINT,
    ace_step_blueprint_path,
    resolve_comfyui_root,
)


def test_resolve_comfyui_root_finds_sibling_install():
    root = resolve_comfyui_root()
    assert root is not None
    assert (root / "main.py").is_file()
    assert root.name == "ComfyUI"


def test_ace_step_blueprint_exists():
    path = ace_step_blueprint_path()
    assert path is not None
    assert path.is_file()
    assert path.name == Path(ACE_STEP_BLUEPRINT).name
