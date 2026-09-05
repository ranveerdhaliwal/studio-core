"""Stem separation via audio-separator."""

from pathlib import Path

from studio_core.config import get_settings
from studio_core.separation_models import COARSE_4STEM
from studio_core.separation_runner import run_separator
from studio_core.library import (
    add_asset,
    load_manifest,
    remove_assets,
    resolve_asset_path,
)
from studio_core.logging import get_logger
from studio_core.models import AssetKind, SourceManifest

logger = get_logger("separate")

STEM_NAMES = ("vocals", "drums", "bass", "other")


def separate(
    source_id: str,
    *,
    force: bool = False,
    model_name: str | None = None,
) -> SourceManifest:
    """Split an ingested source into 4 stems (vocals/drums/bass/other).

    Uses audio-separator (wrapping HTDemucs by default).
    Idempotent: skips if stem assets already exist unless force=True.
    """
    settings = get_settings()
    manifest = load_manifest(source_id, settings)
    if manifest is None:
        raise ValueError(f"No manifest for source '{source_id}' — run ingest first")

    coarse_stems = [
        asset
        for asset in manifest.find_assets(AssetKind.STEM)
        if asset.meta.get("pass") in {None, "coarse"}
    ]
    complete_coarse = {
        asset.meta.get("stem")
        for asset in coarse_stems
        if resolve_asset_path(asset.path, settings).is_file()
    } >= set(STEM_NAMES)
    if not force and complete_coarse:
        logger.info("Stems already exist for %s — skipping (use --force to redo)", source_id)
        return manifest

    audio_assets = manifest.find_assets(AssetKind.AUDIO)
    if not audio_assets:
        raise ValueError(f"No audio asset in manifest for '{source_id}' — run ingest first")
    audio_path = resolve_asset_path(audio_assets[0].path, settings)
    if not audio_path.is_file():
        raise FileNotFoundError(f"Audio file missing: {audio_path}")

    from studio_core.cuda_path import ensure_cuda_lib_path

    ensure_cuda_lib_path()

    output_dir = settings.studio_shared_root / "stems" / source_id
    model = model_name or settings.separator_model or COARSE_4STEM
    output_files = run_separator(audio_path, output_dir, model)
    logger.info("Separator returned: %s", output_files)

    if force:
        for pass_name in (None, "coarse"):
            manifest = remove_assets(
                manifest,
                AssetKind.STEM,
                settings=settings,
                **{"pass": pass_name},
            )

    # Map output files to stem names by filename heuristics
    for fpath_str in output_files:
        fpath = Path(fpath_str)
        if not fpath.is_file():
            fpath = output_dir / fpath.name
        if not fpath.is_file():
            logger.warning("Separator output missing: %s", fpath_str)
            continue
        stem_name = _classify_stem(fpath.stem)
        manifest = add_asset(
            manifest,
            AssetKind.STEM,
            fpath,
            meta={"stem": stem_name, "model": model, "pass": "coarse"},
            settings=settings,
        )

    return manifest


def _classify_stem(filename: str) -> str:
    """Best-effort label from the filename the separator produces."""
    lower = filename.lower()
    for name in STEM_NAMES:
        if name in lower:
            return name
    if "instrumental" in lower or "no_vocal" in lower:
        return "other"
    return "unknown"
