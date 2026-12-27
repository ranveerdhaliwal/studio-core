"""Restore explicitly selected sample files from content-pinned download receipts.

No discovery, login or archive-wide extraction: only the recorded files are restored.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def confined(root: Path, name: str) -> Path:
    relative = PurePosixPath(name.replace("\\", "/"))
    if relative.is_absolute() or ".." in relative.parts or ":" in name:
        raise ValueError(f"Unsafe receipt path: {name}")
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or path == root.resolve():
        raise ValueError(f"Receipt path leaves library: {name}")
    return path


def verified(path: Path, receipt: dict) -> bool:
    return (
        path.is_file()
        and path.stat().st_size == receipt["bytes"]
        and sha256(path) == receipt["sha256"]
    )


def install_stream(destination: Path, receipt: dict, stream) -> None:
    """Bound writes to the recorded size; publish only after SHA verification."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".sample-", dir=destination.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "wb") as output:
            remaining = receipt["bytes"]
            while remaining:
                block = stream.read(min(1024 * 1024, remaining))
                if not block:
                    break
                output.write(block)
                remaining -= len(block)
            if stream.read(1):
                raise ValueError(f"Download/member exceeds recorded size: {destination.name}")
        if not verified(temporary, receipt):
            raise ValueError(f"Content changed or incomplete: {destination.name}")
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def extract_member(archive: Path, receipt: dict, destination: Path) -> None:
    member = receipt["member"]
    confined(Path("/archive-members"), member)
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as container, container.open(member) as stream:
            install_stream(destination, receipt, stream)
    elif archive.suffix in {".rar", ".7z"}:
        executable = shutil.which("7z") or shutil.which("7zz")
        windows = Path("/mnt/c/Program Files/7-Zip/7z.exe")
        archive_arg = str(archive)
        if not executable and windows.is_file():
            executable = str(windows)
            archive_arg = subprocess.check_output(
                ["wslpath", "-w", str(archive)], text=True
            ).strip()
        if not executable:
            raise RuntimeError("RAR/7z restoration needs 7z/7zz or existing Windows 7-Zip")
        # Capture to a temporary stream, never extract arbitrary archive paths.
        with tempfile.TemporaryFile() as stream:
            subprocess.run(
                [executable, "e", "-so", archive_arg, member],
                stdout=stream,
                stderr=subprocess.PIPE,
                check=True,
                timeout=120,
            )
            stream.seek(0)
            install_stream(destination, receipt, stream)
    else:
        with tarfile.open(archive) as container:
            entry = container.getmember(member)
            if not entry.isfile():
                raise ValueError(f"Not a regular archive member: {member}")
            with container.extractfile(entry) as stream:
                install_stream(destination, receipt, stream)


def sync_library(
    root: Path,
    downloads: list[dict],
    extractions: list[dict],
    *,
    restore: bool = False,
    force: bool = False,
    providers: set[str] | None = None,
) -> dict:
    root = root.resolve()
    known = {row["provider"] for row in downloads}
    if providers and providers - known:
        raise ValueError(f"Unknown providers: {sorted(providers - known)}")
    selected = [
        row
        for row in downloads
        if row["state"] == "downloaded" and (not providers or row["provider"] in providers)
    ]
    archives = {row["path"]: row for row in selected}
    members = [row for row in extractions if row["archive"] in archives]
    # Validate every path before making any changes.
    for row in selected + members:
        confined(root, row["path"])
    results = []
    for row in selected + members:
        path = confined(root, row["path"])
        status = "verified" if verified(path, row) else "mismatch" if path.exists() else "missing"
        item = {"path": row["path"], "status": status}
        if restore and status != "verified":
            try:
                if path.exists() and not force:
                    raise ValueError("Existing file differs; preserve it or explicitly use --force")
                if "archive" in row:
                    archive = confined(root, row["archive"])
                    if not verified(archive, archives[row["archive"]]):
                        raise ValueError("Source archive missing or changed")
                    extract_member(archive, row, path)
                else:
                    if not row["url"].startswith("https://"):
                        raise ValueError("Only HTTPS receipt URLs are supported")
                    request = urllib.request.Request(
                        row["url"], headers={"User-Agent": "studio-core sample restore"}
                    )
                    with urllib.request.urlopen(request, timeout=45) as stream:
                        install_stream(path, row, stream)
                item["status"] = "restored"
            except (
                OSError,
                ValueError,
                RuntimeError,
                subprocess.SubprocessError,
                zipfile.BadZipFile,
                tarfile.TarError,
                KeyError,
            ) as exc:
                item.update(status="error", error=str(exc))
        results.append(item)
    ok = all(item["status"] in {"verified", "restored"} for item in results)
    if restore and ok:
        root.mkdir(parents=True, exist_ok=True)
        for name, additions in [("downloads.json", selected), ("extraction.json", members)]:
            path = root / name
            previous = json.loads(path.read_text()) if path.exists() else []
            merged = {row.get("path", row.get("url")): row for row in previous}
            merged.update({row["path"]: row for row in additions})
            data = (json.dumps(list(merged.values()), indent=2) + "\n").encode()
            import io

            install_stream(
                path,
                {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()},
                io.BytesIO(data),
            )
    return {"ok": ok, "files": len(results), "results": results}
