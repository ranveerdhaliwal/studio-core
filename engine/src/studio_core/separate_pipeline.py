"""Optimal multi-pass separation — best model per stage."""

from __future__ import annotations

from studio_core.logging import get_logger
from studio_core.models import SourceManifest
from studio_core.separate import separate
from studio_core.separate_fine import separate_fine
from studio_core.separation_models import COARSE_4STEM, VOCAL_2WAY

logger = get_logger("separate")


def separate_optimal(
    source_id: str,
    *,
    force: bool = False,
) -> SourceManifest:
    """Run the full optimal separation pipeline for a source.

    1. HTDemucs fine-tuned — 4 stems (vocals, drums, bass, other).
    2. Kim Vocal 2 on ``other`` — backing_vocals + other_instrumental.
    """
    logger.info("Optimal separation pass 1/2: %s", COARSE_4STEM)
    manifest = separate(source_id, force=force, model_name=COARSE_4STEM)

    logger.info("Optimal separation pass 2/2: %s on stem other", VOCAL_2WAY)
    manifest = separate_fine(
        source_id,
        stem="other",
        mode="vocals",
        model_name=VOCAL_2WAY,
        force=force,
    )
    return manifest
