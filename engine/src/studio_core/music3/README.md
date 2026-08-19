# Last updated: 2026-08-14

# MiniMax Music 3 — generate backend

Text + lyrics → **one stereo mix** (up to ~5 min, 32 kHz WAV). Then the usual
studio-core path: ingest → `--optimal` separate → harvest → `export-ableton`.

This is **not** a sampler, stem splitter, or playable instrument kit.

## What it is good for

| Goal | Use Music 3? | What to do instead / after |
|------|----------------|----------------------------|
| New full song from a style prompt + lyrics | **Yes** | `studio generate --backend music3` → ingest → Ableton |
| Play your sax / SFZ / harvested kits | No | Free SFZ + `harvest` → `multisample` |
| Remix: drums from song A + lyrics from song B | **No** (does not ingest two tracks) | Harvest A’s drums in Ableton; optional: prompt Music 3 with B’s *lyrics* and a *text* description of A’s style (new audio, not the original beat) |
| Sample another song into Ableton | **No** — do not feed the song into Music 3 | `studio fetch` / `ingest` → `separate --optimal` → harvest → `export-ableton` |

Open weights have **no reference-audio / cover** input. Cover is a separate MiniMax cloud model (`music-cover`) — we do not call it.

## Where things live

| Path | Purpose |
|------|---------|
| `generate_music3.py` | Orchestrator (HTTP or isolated venv) |
| `scripts/music3_generate.py` | Diffusers runner — **only** in `.venv-music3` |
| `scripts/setup_music3.py` | Create that venv (optional `--download` ~63 GB) |
| `engine/.venv-music3/` | Isolated env (gitignored). Never `uv sync` Music 3 into core |
| `studio-shared/models/MiniMax-Music3/` | Recommended weights dir |
| `studio-shared/loops/music3_*.wav` | Generated mixes |

## How it works

1. CLI/API `backend=music3` + `prompt` (style caption) + `lyrics` (`[Verse]` / `[Chorus]` / …).
2. Prefer **local Diffusers** on this machine (1× RTX 5070 12 GB → CPU/leaf offload, slow). SGLang-Omni HTTP needs **two** GPUs — skip unless you add a second card.
3. WAV lands in `loops/`. `--ingest` normalizes it to 44.1 kHz and prints a `source_id`.
4. Run the standard deconstruct/harvest/export pipeline on that id. Ableton is still the editor.

## Setup (one-time, optional until you generate)

```bash
cd engine
python scripts/setup_music3.py              # venv + pip; no 63 GB yet
python scripts/setup_music3.py --download   # when you are ready for disk + time
```

Env (see `engine/.env.example`):

| Variable | Role |
|----------|------|
| `MUSIC3_MODEL_PATH` | Weights dir (default: `studio-shared/models/MiniMax-Music3` or HF cache) |
| `MUSIC3_PYTHON` | Isolated interpreter (default: `.venv-music3/bin/python`) |
| `MUSIC3_OFFLOAD` | `true` (default) — leaf offload for 12 GB VRAM |
| `MUSIC3_BASE_URL` | If set, use SGLang `/v1/audio/speech` instead of local Diffusers |

## CLI

```bash
cd engine
uv run studio generate "Genre: punjabi pop. BPM: 140. Male vocal, dhol, synths." \
  --backend music3 \
  --lyrics-file lyrics.txt \
  --duration 30 \
  --ingest --force
```

`--duration 30` is a first smoke (not a 5-minute song). Offload on 12 GB will be slow.

Then:

```bash
uv run studio separate <SOURCE_ID> --optimal
uv run studio harvest <SOURCE_ID> --stem drums --kind oneshots --force
uv run studio export-ableton <SOURCE_ID> --force
```

Drag `studio-shared/exports/<SOURCE_ID>/` into **Ableton** Places.

## How to verify

```bash
cd engine
uv run pytest -q tests/test_generate_music3.py tests/test_models.py
uv run studio doctor   # "Music 3 (optional)" FAIL until venv + weights exist
```

Do not run a real generate in CI — it needs CUDA + ~63 GB weights.

## License note

MiniMax-Music3 Community License: commercial OK under $20M/year with “MiniMax-Music3”
shown in UI. Generated mixes are new audio; sampling *other people’s songs* still
needs clearance for a commercial release.
