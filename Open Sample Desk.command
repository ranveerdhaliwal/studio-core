#!/bin/bash
set -eu
cd "$(dirname "$0")/engine"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
url="http://127.0.0.1:8000/api/extractor"
if curl -fsS "$url" >/dev/null 2>&1; then
  open "$url"
  exit 0
fi
if ! command -v uv >/dev/null || ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then
  echo "Sample Desk needs uv and FFmpeg. See docs/MAC_LIVE.md for first setup."
  read -r -p "Press Return to close."
  exit 1
fi
uv sync --frozen --python 3.11
(
  for attempt in {1..90}; do
    if curl -fsS "$url" >/dev/null 2>&1; then
      open "$url"
      exit 0
    fi
    sleep 1
  done
) &
exec .venv/bin/studio serve --host 127.0.0.1 --port 8000
