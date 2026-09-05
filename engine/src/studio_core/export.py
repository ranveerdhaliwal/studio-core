"""Assemble a drag-ready export folder for one source.

Collects everything produced for a source (stems, sections, one-shots, loops,
kits, MIDI) into a single tidy folder with a README describing BPM, key and
contents — so importing into Ableton is one drag, not a folder hunt.

We deliberately do NOT synthesize a .als session (Live's format is gzipped XML
and brittle to fake). An organized folder + README is the reliable ceiling.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from studio_core.analyze import analyze
from studio_core.config import get_settings
from studio_core.library import (
    load_manifest,
    resolve_asset_path,
    validate_path_component,
)
from studio_core.logging import get_logger
from studio_core.models import AssetKind

logger = get_logger("export")

# manifest asset kind -> export subfolder
_KIND_DIRS = {
    AssetKind.STEM: "stems",
    AssetKind.SECTION: "sections",
    AssetKind.ONESHOT: "oneshots",
    AssetKind.LOOP: "loops",
    AssetKind.MIDI: "midi",
    AssetKind.KIT: "kits",
}


@dataclass
class ExportResult:
    source_id: str
    directory: Path
    copied: dict[str, int] = field(default_factory=dict)
    bpm: float | None = None
    key: str | None = None


def export_ableton(
    source_id: str,
    *,
    with_analysis: bool = True,
    force: bool = False,
) -> ExportResult:
    """Copy a source's assets into exports/<source_id>/ with a README."""
    settings = get_settings()
    manifest = load_manifest(source_id, settings)
    if manifest is None:
        raise ValueError(f"No manifest for '{source_id}' — run ingest first")

    validate_path_component(source_id, label="source ID")
    export_dir = settings.studio_shared_root / "exports" / source_id
    if force and export_dir.is_dir():
        shutil.rmtree(export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)

    result = ExportResult(source_id=source_id, directory=export_dir)
    claimed_destinations: dict[Path, Path] = {}

    for asset in manifest.assets:
        subdir = _KIND_DIRS.get(asset.kind)
        if subdir is None:
            continue
        src = resolve_asset_path(asset.path, settings)
        if not src.exists():
            logger.warning("Skipping missing asset: %s", src)
            continue
        dest_dir = export_dir / subdir
        if asset.kind in {AssetKind.SECTION, AssetKind.ONESHOT, AssetKind.LOOP}:
            stem = str(asset.meta.get("stem") or "full")
            validate_path_component(stem, label="stem label")
            dest_dir /= stem
        dest_dir.mkdir(parents=True, exist_ok=True)
        # Stems: prefix with the stem name for clarity in Live's browser.
        if asset.kind == AssetKind.STEM and asset.meta.get("stem"):
            stem = str(asset.meta["stem"])
            validate_path_component(stem, label="stem label")
            pass_name = str(asset.meta.get("pass") or "coarse")
            validate_path_component(pass_name, label="separation pass")
            if pass_name != "coarse":
                dest_dir /= pass_name
                dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / f"{stem}{src.suffix}"
        else:
            dest = dest_dir / src.name
        if src.is_dir():
            dest = dest_dir / src.name
            previous_source = claimed_destinations.get(dest)
            if previous_source is not None and previous_source != src:
                raise ValueError(
                    f"Two assets map to the same export destination: {dest}"
                )
            claimed_destinations[dest] = src
            shutil.copytree(src, dest, dirs_exist_ok=True)
        else:
            previous_source = claimed_destinations.get(dest)
            if previous_source is not None and previous_source != src:
                raise ValueError(
                    f"Two assets map to the same export destination: {dest}"
                )
            claimed_destinations[dest] = src
            shutil.copy2(src, dest)
        result.copied[subdir] = result.copied.get(subdir, 0) + 1

    if with_analysis:
        try:
            a = analyze(source_id)
            result.bpm = a.bpm
            result.key = f"{a.key} {a.mode}" if a.key else None
        except Exception as exc:  # noqa: BLE001
            logger.warning("Analysis for export README failed: %s", exc)

    _write_readme(result, manifest.original_path)
    _copy_reports(export_dir, source_id, settings)
    (export_dir / "manifest.json").write_text(
        manifest.model_dump_json(indent=2), encoding="utf-8"
    )

    logger.info("Exported %s → %s (%s)", source_id, export_dir, result.copied)
    return result


def _write_readme(result: ExportResult, original: Path | None) -> None:
    contents = "\n".join(
        f"  {sub:<10} {n} file(s)" for sub, n in sorted(result.copied.items())
    ) or "  (nothing exported yet — run separate / sections / harvest first)"
    bpm = f"{result.bpm} BPM" if result.bpm else "unknown BPM"
    key = result.key or "unknown key"
    text = f"""{result.source_id}
studio-core export — drag this folder's contents into Ableton.

Tempo : {bpm}
Key   : {key}
Origin: {original or "unknown"}

Contents:
{contents}

Tips:
  * Set the Live project tempo to the BPM above (verify by ear — trap/DJ mixes
    can read half/double).
  * Add this folder to Live's Places sidebar to drag stems/loops onto tracks.
  * Play a kit: drag a kit folder's WAVs into Sampler, or the source chop into
    Simpler (repitches across the MiniLab). See each kit's own README.
  * Layer labels + vocal analysis: see reports/identify.json and reports/vocals.json.
"""
    (result.directory / "README.txt").write_text(text, encoding="utf-8")


def _copy_reports(export_dir: Path, source_id: str, settings) -> None:
    """Copy analysis reports into the export bundle."""
    reports_src = settings.studio_shared_root / "reports"
    if not reports_src.is_dir():
        return
    dest = export_dir / "reports"
    dest.mkdir(parents=True, exist_ok=True)
    for pattern in (f"{source_id}_vocals.json", f"{source_id}_identify.json"):
        src = reports_src / pattern
        if src.is_file():
            shutil.copy2(src, dest / pattern.replace(f"{source_id}_", ""))
