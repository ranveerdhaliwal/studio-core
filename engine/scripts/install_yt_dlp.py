#!/usr/bin/env python3
"""Download yt-dlp release binary into engine/.bin/yt-dlp.

Port of video-app ``scripts/install-yt-dlp.mjs``.

Environment:
  SKIP_YT_DLP_INSTALL=1  — skip download
  YT_DLP_VERSION=latest  — or pin e.g. 2024.11.04
"""

from __future__ import annotations

import os
import stat
import sys
import urllib.request
from pathlib import Path

ENGINE_ROOT = Path(__file__).resolve().parents[1]
BIN_DIR = ENGINE_ROOT / ".bin"
TARGET = BIN_DIR / ("yt-dlp.exe" if os.name == "nt" else "yt-dlp")

VERSION = os.environ.get("YT_DLP_VERSION", "latest").strip() or "latest"
RELEASE_BASE = (
    "https://github.com/yt-dlp/yt-dlp/releases/latest/download"
    if VERSION == "latest"
    else f"https://github.com/yt-dlp/yt-dlp/releases/download/{VERSION}"
)
DOWNLOAD_URL = f"{RELEASE_BASE}/{TARGET.name}"


def main() -> int:
    if os.environ.get("SKIP_YT_DLP_INSTALL", "").strip() == "1":
        print("[install-yt-dlp] SKIP_YT_DLP_INSTALL=1, skipping.")
        return 0

    BIN_DIR.mkdir(parents=True, exist_ok=True)
    if TARGET.is_file() and TARGET.stat().st_size > 0:
        print(f"[install-yt-dlp] already present at {TARGET} — skipping.")
        return 0

    partial = TARGET.with_suffix(TARGET.suffix + ".partial")
    try:
        partial.unlink(missing_ok=True)
        print(f"[install-yt-dlp] downloading {DOWNLOAD_URL} -> {TARGET}")
        with urllib.request.urlopen(DOWNLOAD_URL, timeout=120) as resp:
            partial.write_bytes(resp.read())
        partial.replace(TARGET)
        if os.name != "nt":
            mode = TARGET.stat().st_mode
            TARGET.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        size_mb = TARGET.stat().st_size / (1024 * 1024)
        print(f"[install-yt-dlp] OK ({size_mb:.2f} MB) -> {TARGET}")
        return 0
    except Exception as exc:  # noqa: BLE001
        partial.unlink(missing_ok=True)
        print(f"[install-yt-dlp] WARN: failed to download yt-dlp ({exc}).")
        print(
            "[install-yt-dlp] Fall back to system PATH "
            "(apt install yt-dlp / brew install yt-dlp) or set YT_DLP_BIN."
        )
        return 0


if __name__ == "__main__":
    sys.exit(main())
