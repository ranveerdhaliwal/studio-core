"""Fine-grained stem separation — second pass on a stem or 6-stem Demucs.

Typical use: the 4-stem ``other`` bucket still contains backing vocals, hooks,
and synths mixed together. Re-running a vocal-focused model on ``other`` pulls
out ``backing_vocals`` (the repeating hook vox in Saun Di Jhadi) separately from
``other_instrumental``.
"""

from __future__ import annotations

from pathlib import Path

from studio_core.config import get_settings
from studio_core.library import (
    add_asset,
    load_manifest,
    resolve_audio,
)
from studio_core.logging import get_logger
from studio_core.models import AssetKind, SourceManifest
from studio_core.separate import _classify_stem

logger = get_logger("separate")

# Re-run Demucs on a mixed stem (e.g. ``other``) — vocals output ≈ backing/hook vox.
# Kim_Vocal_2.onnx is sharper but needs ml-dtypes>=0.5 (conflicts with basic-pitch TF).
VOCAL_REFINE_MODEL = "htdemucs_ft.yaml"
# Full 6-stem Demucs (adds guitar + piano vs 4-stem).
SIX_STEM_MODEL = "htdemucs_6s.yaml"


def _run_separator(
    audio_path: Path,
    output_dir: Path,
    model: str,
) -> list[str]:
    from studio_core.cuda_path import ensure_cuda_lib_path

    ensure_cuda_lib_path()
    from audio_separator.separator import Separator  # type: ignore[import-untyped]

    output_dir.mkdir(parents=True, exist_ok=True)
    separator = Separator(output_dir=str(output_dir), output_format="wav")
    separator.load_model(model_filename=model)
    logger.info("Fine separate %s with %s → %s", audio_path, model, output_dir)
    return separator.separate(str(audio_path))


def _map_fine_stem(filename: str, *, parent: str | None, mode: str) -> str:
    """Map separator output filename to a manifest stem label."""
    base = _classify_stem(filename)
    lower = filename.lower()

    if mode == "vocals" and parent:
        if base == "vocals" or "vocal" in lower:
            return "backing_vocals" if parent == "other" else f"{parent}_vocals"
        if base in ("drums", "bass"):
            return f"{parent}_{base}"  # bleed from parent stem, keep labeled
        if base == "other" or "instrumental" in lower or "no_vocal" in lower:
            return "other_instrumental" if parent == "other" else f"{parent}_instrumental"
        return f"{parent}_{base}"

    if mode == "6stem":
        for name in ("guitar", "piano", "drums", "bass", "vocals", "other"):
            if name in lower:
                return name
    return base if base != "unknown" else Path(filename).stem


def separate_fine(
    source_id: str,
    *,
    stem: str = "other",
    mode: str = "vocals",
    model_name: str | None = None,
    force: bool = False,
) -> SourceManifest:
    """Refine an existing stem or run 6-stem separation.

    Modes:
      * ``vocals`` — re-separate ``--stem`` (default ``other``) with a vocal model.
        Adds ``backing_vocals`` + ``other_instrumental`` when parent is ``other``.
      * ``6stem`` — run htdemucs_6s on the full mix (guitar, piano, …).
    """
    settings = get_settings()
    manifest = load_manifest(source_id, settings)
    if manifest is None:
        raise ValueError(f"No manifest for '{source_id}' — run ingest first")

    if mode == "6stem":
        audio_path = resolve_audio(source_id, settings=settings)
        model = model_name or SIX_STEM_MODEL
        parent = None
        out_dir = settings.studio_shared_root / "stems" / source_id / "fine_6s"
        fine_tag = "6stem"
    else:
        audio_path = resolve_audio(source_id, stem=stem, settings=settings)
        model = model_name or VOCAL_REFINE_MODEL
        parent = stem
        out_dir = settings.studio_shared_root / "stems" / source_id / f"fine_{stem}"
        fine_tag = f"fine_{stem}"

    if not force:
        existing = [
            a for a in manifest.find_assets(AssetKind.STEM)
            if a.meta.get("pass") == fine_tag
        ]
        if existing:
            logger.info("Fine stems (%s) exist for %s — skipping", fine_tag, source_id)
            return manifest

    output_files = _run_separator(audio_path, out_dir, model)

    if force:
        manifest.assets = [
            a for a in manifest.assets
            if a.meta.get("pass") != fine_tag
        ]

    for fpath_str in output_files:
        fpath = Path(fpath_str)
        if not fpath.is_file():
            fpath = out_dir / Path(fpath_str).name
        if not fpath.is_file():
            continue
        stem_label = _map_fine_stem(fpath.stem, parent=parent, mode=mode)
        manifest = add_asset(
            manifest,
            AssetKind.STEM,
            fpath,
            meta={
                "stem": stem_label,
                "model": model,
                "pass": fine_tag,
                "parent_stem": parent,
            },
            settings=settings,
        )

    return manifest
