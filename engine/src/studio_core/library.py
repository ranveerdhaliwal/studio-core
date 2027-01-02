"""Shared folder I/O — manifests, paths, idempotent checks."""

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO, Callable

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


def store_original(
    stream_in: BinaryIO, destination: Path, *, inspect: Callable[[Path], None] | None = None
) -> Path:
    """Stage and publish a complete original without replacing an earlier recording."""
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        path = Path(staging) / destination.name
        digest = hashlib.sha256()
        with path.open("wb") as stream:
            while chunk := stream_in.read(1024 * 1024):
                stream.write(chunk)
                digest.update(chunk)
        if inspect is not None:
            inspect(path)
        alternate = destination.with_name(
            f"{destination.stem}-{digest.hexdigest()[:16]}{destination.suffix}"
        )
        for candidate in (destination, alternate):
            try:
                # A same-filesystem link publishes atomically without clobbering
                # a concurrent upload. Removing the staged link is safe.
                os.link(path, candidate)
            except FileExistsError:
                if candidate.is_symlink() or not candidate.is_file():
                    continue
                with candidate.open("rb") as previous:
                    if hashlib.file_digest(previous, "sha256").digest() != digest.digest():
                        continue
            return candidate
    raise FileExistsError("Name already in use. Rename the file and retry.")


def manifest_path(source_id: str, settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    validate_path_component(source_id, label="source ID")
    return shared_path("manifests", f"{source_id}.json", settings)


def load_manifest(source_id: str, settings: Settings | None = None) -> SourceManifest | None:
    path = manifest_path(source_id, settings)
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return SourceManifest.model_validate(data)


def save_manifest(manifest: SourceManifest, settings: Settings | None = None) -> Path:
    """Atomically persist a manifest so interruption cannot leave partial JSON."""
    settings = settings or get_settings()
    path = manifest_path(manifest.source_id, settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = manifest.model_dump_json(indent=2)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".manifest-",
            suffix=".tmp",
            delete=False,
        ) as handle:
            handle.write(payload)
            temp_path = Path(handle.name)
        temp_path.replace(path)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()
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
    """Add or replace an asset at the same kind/path, then save."""
    path = Path(path)
    manifest.assets = [
        asset
        for asset in manifest.assets
        if not (asset.kind == kind and asset.path == path)
    ]
    manifest.assets.append(
        AssetRecord(kind=kind, path=path, meta=meta or {})
    )
    manifest.updated_at = datetime.now(timezone.utc)
    save_manifest(manifest, settings)
    return manifest


def remove_assets(
    manifest: SourceManifest,
    kind: AssetKind,
    *,
    settings: Settings | None = None,
    **meta_match: Any,
) -> SourceManifest:
    """Remove only assets matching a kind and optional metadata scope."""
    previous_count = len(manifest.assets)
    manifest.assets = [
        asset
        for asset in manifest.assets
        if not (
            asset.kind == kind
            and all(asset.meta.get(key) == value for key, value in meta_match.items())
        )
    ]
    if len(manifest.assets) != previous_count:
        manifest.updated_at = datetime.now(timezone.utc)
        save_manifest(manifest, settings)
    return manifest


def validate_path_component(value: str, *, label: str = "name") -> str:
    """Reject empty or path-like values intended to be one filename component."""
    if (
        not value
        or value in {".", ".."}
        or "/" in value
        or "\\" in value
        or any(ord(char) < 32 for char in value)
    ):
        raise ValueError(f"Invalid {label}: {value!r}")
    return value


def shared_path(subdir: str, filename: str, settings: Settings | None = None) -> Path:
    """Build a path inside the shared root, ensuring parent exists."""
    settings = settings or get_settings()
    root = settings.studio_shared_root.resolve()
    p = settings.studio_shared_root / subdir / filename
    try:
        p.resolve().relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Path escapes studio shared root: {subdir}/{filename}") from exc
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def resolve_asset_path(stored: Path, settings: Settings | None = None) -> Path:
    """Resolve a manifest asset path to a real file.

    Manifest paths are stored relative to the engine working directory
    (e.g. ``studio-shared/audio/x.wav``). Try it as-is, then relative to the
    shared root's parent, so lookups work regardless of the current directory.
    """
    settings = settings or get_settings()
    stored = Path(stored)
    if stored.is_absolute() and stored.is_file():
        return stored
    if stored.is_file():
        return stored.resolve()
    # Fall back: relative to the shared root's parent (where the prefix lives).
    candidate = (settings.studio_shared_root.parent / stored).resolve()
    if candidate.is_file():
        return candidate
    # Last resort: strip a leading shared-root name and rejoin under the root.
    parts = stored.parts
    root_name = settings.studio_shared_root.name
    if root_name in parts:
        idx = parts.index(root_name)
        candidate = settings.studio_shared_root.joinpath(*parts[idx + 1 :]).resolve()
        if candidate.is_file():
            return candidate
    return stored


def resolve_audio(
    source_id: str,
    *,
    stem: str | None = None,
    file_path: Path | None = None,
    settings: Settings | None = None,
) -> Path:
    """Resolve the audio file to operate on for a source / stem / explicit file.

    Precedence: explicit ``file_path`` > named ``stem`` > the source's main audio.
    Raises with an actionable message when nothing usable is found.
    """
    settings = settings or get_settings()

    if file_path is not None:
        p = Path(file_path).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Audio file not found: {p}")
        return p

    manifest = load_manifest(source_id, settings)
    if manifest is None:
        raise ValueError(f"No manifest for source '{source_id}' — run ingest first")

    if stem is not None:
        assets = manifest.find_assets(AssetKind.STEM, stem=stem)
        if not assets:
            raise ValueError(f"No '{stem}' stem for '{source_id}' — run separate first")
    else:
        assets = manifest.find_assets(AssetKind.AUDIO)
        if not assets:
            raise ValueError(f"No audio for '{source_id}' — run ingest first")

    p = resolve_asset_path(assets[0].path, settings)
    if not p.is_file():
        raise FileNotFoundError(f"Audio file missing: {p}")
    return p
