# Last updated: 2026-07-13

# YouTube → studio-core pipeline

Download a YouTube track as MP3, then run ingest / stem separation / analysis in one command.

## What it is

Wraps **yt-dlp** (same patterns as `video-app` `ytdlp.service.ts`) for full-track **audio extraction**, then chains existing studio-core steps:

```
YouTube URL → MP3 (sources/) → ingest (WAV) → separate (4 stems) → analyze (BPM/key) → identify (stem labels)
```

## Where things live

| Path | Purpose |
|------|---------|
| `studio_core/youtube/download.py` | yt-dlp MP3 download, cookie args, idempotent reuse |
| `studio_core/youtube/fetch.py` | One-shot pipeline orchestration |
| `studio_core/binpath.py` | Resolve `yt-dlp`, `ffmpeg`, `ffprobe` |
| `scripts/install_yt_dlp.py` | Bundle yt-dlp into `engine/.bin/` |

## CLI

```bash
cd engine

# Download MP3 only
uv run studio download "https://www.youtube.com/watch?v=VIDEO_ID"

# Full pipeline (recommended)
uv run studio fetch "https://www.youtube.com/watch?v=VIDEO_ID"

# Flags
uv run studio fetch URL --force
uv run studio fetch URL --no-identify
uv run studio fetch URL --no-separate --no-analyze --no-identify  # download + ingest only
```

Requires `uv sync --extra ml` for `separate` (GPU Demucs).

## HTTP API

`POST /api/fetch` with JSON body:

```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "force": false,
  "separate_stems": true,
  "analyze_tempo": true,
  "identify_stems": true
}
```

Returns `{ "job_id": "..." }` — poll `GET /api/jobs/{job_id}`.

## Environment

| Variable | Purpose |
|----------|---------|
| `YOUTUBE_COOKIES_FILE` | Netscape cookies.txt when YouTube blocks downloads |
| `YOUTUBE_COOKIES_BROWSER` | e.g. `chrome` for `--cookies-from-browser` |
| `YT_DLP_BIN` | Override yt-dlp path |
| `FFMPEG_BIN` | Override ffmpeg (also used by ingest) |

## Setup yt-dlp

```bash
cd engine
python scripts/install_yt_dlp.py
# or: apt install yt-dlp / brew install yt-dlp
uv run studio doctor   # should show yt-dlp available
```

Keep yt-dlp updated: `yt-dlp -U` (YouTube changes often).

## How to verify

```bash
cd engine
uv run pytest tests/test_youtube.py tests/test_youtube_fetch.py -q
```

Integration (network + ML):

```bash
uv run studio fetch "https://www.youtube.com/watch?v=VIDEO_ID" --force
```

## Related

- `dev-space/docs/starters/YOUTUBE_DLP_STARTER.md` — segment download / ffmpeg patterns (video-app)
- `video-app/video-pipeline-backend/src/services/ytdlp.service.ts` — reference implementation
