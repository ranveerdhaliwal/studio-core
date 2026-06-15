"""Shared folder I/O — manifests, paths, idempotent checks."""

import hashlib
import json
from pathlib import Path

from studio_core.config import SHARED_SUBDIRS, Settings, get_settings
from studio_core.logging import get_logger
from studio_core.models import AssetKind, AssetRecord, SourceManifest

logger = get_logger("library")


def ensure_shared_layout(settings: Settings | None = None) -> list[Path]:
    """Create shared root subfolders if missing. Returns paths created."""
    settings = settings or get_settings()
    root = settings.studio_shared_root
    created: list[Path] = []
    root.mkdir(parents=True, exist_ok=True)
    for name in SHARED_SUBDIRS:
        sub = root / name
        if not sub.exists():
            sub.mkdir(parents=True, exist_ok=True)
            created.append(sub)
            logger.info("Created %s", sub)
    return created


def manifest_path(source_id: str, settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    return settings.studio_shared_root / "manifests" / f"{source_id}.json"


def load_manifest(source_id: str, settings: Settings | None = None) -> SourceManifest | None:
    path = manifest_path(source_id, settings)
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return SourceManifest.model_validate(data)


def save_manifest(manifest: SourceManifest, settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    path = manifest_path(manifest.source_id, settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        manifest.model_dump_json(indent=2),
        encoding="utf-8",
    )
    logger.info("Saved manifest %s", path)
    return path


def source_id_from_path(file_path: Path) -> str:
    """Deterministic source ID from file path: stem + short hash of absolute path."""
    h = hashlib.sha256(str(file_path.resolve()).encode()).hexdigest()[:8]
    safe_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in file_path.stem)
    return f"{safe_stem}_{h}"


def get_or_create_manifest(
    source_id: str,
    original_path: Path | None = None,
    settings: Settings | None = None,
) -> SourceManifest:
    """Load existing manifest or create a new one."""
    m = load_manifest(source_id, settings)
    if m is not None:
        return m
    return SourceManifest(source_id=source_id, original_path=original_path)


def add_asset(
    manifest: SourceManifest,
    kind: AssetKind,
    path: Path,
    meta: dict | None = None,
    settings: Settings | None = None,
) -> SourceManifest:
    """Append an asset record to the manifest and save."""
    from datetime import datetime, timezone

    manifest.assets.append(
        AssetRecord(kind=kind, path=path, meta=meta or {})
    )
    manifest.updated_at = datetime.now(timezone.utc)
    save_manifest(manifest, settings)
    return manifest


def shared_path(subdir: str, filename: str, settings: Settings | None = None) -> Path:
    """Build a path inside the shared root, ensuring parent exists."""
    settings = settings or get_settings()
    p = settings.studio_shared_root / subdir / filename
    p.parent.mkdir(parents=True, exist_ok=True)
    return p
