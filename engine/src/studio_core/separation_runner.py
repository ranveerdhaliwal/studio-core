"""Shared audio-separator runner."""

from __future__ import annotations

from pathlib import Path

from studio_core.logging import get_logger

logger = get_logger("separate")


def run_separator(audio_path: Path, output_dir: Path, model: str) -> list[str]:
    """Run one separation pass; returns output filenames from the library."""
    from studio_core.cuda_path import ensure_cuda_lib_path

    ensure_cuda_lib_path()
    from audio_separator.separator import Separator  # type: ignore[import-untyped]

    output_dir.mkdir(parents=True, exist_ok=True)
    separator = Separator(output_dir=str(output_dir), output_format="wav")
    separator.load_model(model_filename=model)
    logger.info("Separate %s with %s → %s", audio_path, model, output_dir)
    return separator.separate(str(audio_path))
