# studio-core — agent context

Orientation for an AI agent (Cursor) picking up this repo. **Read this first**, then
`docs/STATUS.md` and `docs/REMIX_WORKFLOW.md` for current intent/workflows.
`PLAN.md` preserves the older roadmap.

**Last updated:** 2026-12-31

---

## What this is

A local-first toolkit for **manually remixing existing songs**, preparing stems and
sampled instruments. The user does not want generated AI songs and does not need to
buy a DAW or MIDI keyboard to continue. Windows LMMS keyboard recording was tested;
Resolve is the current requested mixing surface (MCP import is not yet verified).

**Read [docs/REMIX_WORKFLOW.md](docs/REMIX_WORKFLOW.md) before remix work.** It records
our listening lessons, paths, current mix controls, quality limits and handoff steps.
Use `engine/recipes/dtmf-san-francisco.json` for the current mix and the template beside
it for future songs. Edit recipes rather than adding another one-off builder.

For free sounds and keyboard kits, read `docs/SAMPLE_LIBRARY.md`. No paid sample
subscriptions; prefer anonymous downloads. `engine/scripts/restore_free_samples.py`
verifies/restores the recorded free selection by hash; `build_sample_library_review.py`
rebuilds the local browser. Keep source/access evidence in the linked research ledger.
The 25-note piano kit sounded okay to the user on 2026-11-04; MiniLab playing is pending.
Git saves code/receipts, not the ignored audio folders: never describe a push as an audio backup.

- Render/validate from `engine/`: `uv run studio remix validate recipes/<name>.json`,
  then `uv run studio remix render recipes/<name>.json --publish`.
- Keep only the latest listening mixes in repo-root `review/`, using stable filenames.
  Publish after verification; retain older renders and the original source audio.
- Keep shared vocal/music speed maps together. Longer musical fades can start before
  a protected vocal entrance. Gain, timing, fades and source quality are separate controls.
- Track source URLs/model hashes/results in the existing research ledger. Numerical
  checks are not proof of musical quality or a substitute for user listening.
- No full-song generation setup, hardware purchase or paid DAW is needed for this workflow.

```
Deconstruct → Arrange recipe → Review → Edit in DAW
(stems)        (timing/levels)   (MP3)    (aligned WAVs)
                 Optional: harvest → playable sample kit
```

**The user runs commands via Cursor**, not manually in a terminal. Your job: run the CLI,
report real output, update manifests/docs when behavior changes.

Read `.cursor/rules/studio-core.mdc`: read before write, code against real output, one phase
at a time, small diffs, **wrap don't reimplement** (use audio-separator/Demucs — don't write
a custom stem splitter), idempotent + `--force`.

---

## Cursor agent playbook

### Always

1. **`cd engine`** before any `uv run studio …` command.
2. On this WSL host, use the available shell permission mechanism when the sandbox
   cannot launch commands/access `.venv`; this session uses `sandbox_permissions="require_escalated"`.
   Do not pass unsupported legacy `required_permissions` arguments. Prefer the existing
   `.venv/bin/studio` or `/home/ranveer/.local/bin/uv` when `uv` is absent from PATH.
3. Use **`uv sync --extra ml --extra dev`** when ML commands (`separate`, `transcribe`) are
   needed (not just `uv sync`).
4. Add **`--force`** to redo a step that already ran (idempotent skip otherwise).
5. After a pipeline step, **read the manifest** or list output files — don't assume success
   from exit code alone.

### Verify environment

```bash
cd engine
uv run studio doctor
```

**16/20 checks passing is normal.** Expected FAILs (optional): ComfyUI, timbre/RAVE,
ACE-Step fixture, Music 3 (until isolated venv + ~63 GB weights). `audio-separator models`
FAIL until first `separate` downloads them.

**Must PASS for separation:** `import audio_separator`, `import basic_pitch`, **PyTorch CUDA
(separate)** (RTX 5070 on this machine).

### One-time setup (already done on this machine)

```bash
sudo apt-get update
sudo apt-get install -y build-essential
cd engine
uv lock && uv sync --extra ml --extra dev
```

Deps pinned in `pyproject.toml`: `numpy>=1.26.4,<2` (TensorFlow/basic-pitch), `onnxruntime-gpu`
(audio-separator). `cuda_path.ensure_cuda_lib_path()` runs before ML imports so onnxruntime
finds `libcudart` via torch's bundled `nvidia/cu13/lib` on WSL.

---

## Reference tracks — source IDs

All ingested to `engine/studio-shared/audio/`. Use these IDs in every command.

| Track | Source ID | Stems |
|-------|-----------|-------|
| We Trying to Stay Alive | `We_Trying_to_Stay_Alive__hckafT3wE2M__6533fab1` | ✅ 4 stems |
| Saun Di Jhadi | `Saun_Di_Jhadi_-_OtaaL__Official_Video___P9bTSWB1cnc__c10d154e` | ✅ 4 stems |
| 9:45 Desi Mix | `9_45__Desi_Mix____DJ_Nick_Dhillon___Prabh___Latest_Punjabi_Songs_Mix_2023__q3qlOdxW0oI__ab8359a6` | ✅ 4 stems |
| Chandigarh | `Chandigarh__Full_Video__Pardeep_Sran___Sukh_Lotey___Gauri_Virdi___Punjabi_songs___Punjabi_Songs__oi_iKzfPcnc__6b8b636c` | ✅ 4 stems |

Stem output: `studio-shared/stems/<source_id>/*_(Vocals|Drums|Bass|Other)_htdemucs_ft.wav`

Models cache: `/tmp/audio-separator-models/` (downloaded on first separate, ~25–30s per song
on GPU).

---

## Full command reference

All commands: `cd engine && uv run studio <command> …`

| Command | Purpose | ML extra? |
|---------|---------|-----------|
| `remix validate/render <recipe> [--publish] [--force]` | Versioned editable mixes; stable review copy after verification | no |
| `doctor` | Environment readiness | ml for import checks |
| `download <url>` | YouTube → MP3 in `sources/` | no (needs yt-dlp) |
| `fetch <url>` | YouTube → MP3 → ingest → separate → analyze → identify | **yes** for separate |
| `ingest <path>` | Normalize to WAV + manifest | no |
| `analyze <id> [--stem X]` | BPM + key + beats | no |
| `separate <id> [--force] [--optimal] [--fine] [--fine-stem other] [--fine-mode vocals\|6stem]` | 4 stems; `--optimal` = Demucs + Kim on `other` | **yes** |
| `sections <id> [--stem X] [--force]` | Structural section WAVs | no |
| `harvest <id> [--stem X] [--kind both\|oneshots\|loops] [--force]` | One-shots + loops | no |
| `multisample --from <chop.wav> [--id <id>] [--low C2] [--high C5] [--name kit]` | Keyboard kit | no |
| `export-ableton <id> [--force]` | Drag-ready export folder + reports | no |
| `vocals <id> [--stem vocals]` | Pitch / autotune report JSON | no |
| `identify <id>` | Per-stem layer labels JSON | no |
| `transcribe <id> [--stem X]` | Audio → MIDI | yes |
| `pattern --bpm N --kick …` | MIDI drum/bass pattern | no |
| `generate "prompt"` | ACE-Step loop (ComfyUI) or `--backend music3` full song | optional |
| `timbre --input … --model …` | RAVE timbre transfer | timbre extra |
| `serve` | HTTP API + panel | no |

### Standard pipeline per song (copy-paste for agents)

Replace `<ID>` with a source ID from the table above.

```bash
cd engine

# 1. Deconstruct
uv run studio analyze <ID>
uv run studio separate <ID> --optimal --force
# Pass 1: htdemucs_ft → vocals/drums/bass/other (~25–30s GPU)
# Pass 2: Kim_Vocal_2 on other → backing_vocals + other_instrumental (~8s)

# 2. Harvest (cleaner on stems after separate)
uv run studio sections <ID> --stem other --force
uv run studio harvest <ID> --stem other --kind both --force
uv run studio harvest <ID> --stem backing_vocals --kind both --force
uv run studio harvest <ID> --stem drums --kind oneshots --force
uv run studio vocals <ID> --stem vocals
uv run studio identify <ID>

# 3. Play — build a kit from a harvested chop
uv run studio multisample \
  --from studio-shared/oneshots/<ID>/other/oneshot_01.wav \
  --id <ID> --low C2 --high C4 --name <ID>_hook_kit --force

# 4. Produce — one Ableton folder
uv run studio export-ableton <ID> --force
```

Output lands in `studio-shared/exports/<ID>/` with `README.txt` (BPM, key, file list).

### Separation models (optimal pipeline)

| Pass | Model | Output |
|------|-------|--------|
| Coarse | `htdemucs_ft.yaml` | vocals, drums, bass, other |
| Fine (`--optimal` / `--fine`) | `Kim_Vocal_2.onnx` on `other` | `backing_vocals`, `other_instrumental` |
| Optional | `htdemucs_6s.yaml` (`--fine-mode 6stem`) | + guitar, piano |

`studio fetch` runs `--optimal` automatically. Pin: `onnx>=1.14,<1.19` (Kim + basic-pitch/TF).

### Remaining agent todo

Saun Di has Kim fine pass + harvest/export. Re-run `--optimal` on the other three tracks
when improving stems; then harvest `backing_vocals` + re-export.

Music 3 is wired (`studio generate --backend music3`) but **weights are not downloaded**.
Do not `uv sync` Music 3 into the core venv. Setup: `python scripts/setup_music3.py`
then `--download` (~63 GB) when ready to smoke a **30s** offload gen. Details:
`engine/src/studio_core/music3/README.md`.

### Generate a new AI song (Music 3) then Ableton

```bash
cd engine
uv run studio generate "Genre: … BPM: … Vocals: … Arrangement: …" \
  --backend music3 --lyrics-file lyrics.txt --duration 30 --ingest --force
# → copy source_id, then standard pipeline (separate --optimal, harvest, export-ableton)
```

Sampling an **existing** song: `fetch` / `ingest`, **not** Music 3.

### Ingest a new song

```bash
# From a local file
uv run studio ingest "/path/to/song.mp3"
# → prints new source_id; then run the standard pipeline above

# From YouTube (one shot: download + ingest + separate + analyze + identify)
cd engine
python scripts/install_yt_dlp.py   # once, or apt install yt-dlp
uv run studio fetch "https://www.youtube.com/watch?v=VIDEO_ID"
# → prints source_id + stem paths

# Download only (then run pipeline manually)
uv run studio download "https://www.youtube.com/watch?v=VIDEO_ID"
uv run studio ingest "studio-shared/sources/<file>.mp3"
```

See `engine/src/studio_core/youtube/README.md` for cookies/env when YouTube blocks downloads.

Previously, reference tracks were downloaded via **video-app** into `video-app/downloads/` then ingested locally. `studio fetch` replaces that handoff for new tracks.

---

## Repo layout

| Path | Purpose |
|------|---------|
| `engine/` | Python engine — FastAPI + Typer CLI + all DSP/ML |
| `engine/src/studio_core/` | Package (one module per capability) |
| `engine/studio-shared/` | Data root (`STUDIO_SHARED_ROOT`) — audio, stems, exports |
| `engine/tests/` | pytest (isolated temp shared root per test) |
| `panel/` | Vite/React UI (optional) |
| `daw/` | Ableton + MCP bridge docs |
| `PLAN.md` | Goals, gaps, build order |
| `USER_GUIDE.md` | User-facing how-to |

### Shared folder layout (`studio-shared/`)

```
sources/      # original copies
audio/        # normalized 44.1k WAV
stems/<id>/   # vocals, drums, bass, other
sections/<id>/<stem|full>/
oneshots/<id>/<stem|full>/
loops/<id>/<stem|full>/
instruments/  # multisample kits
exports/<id>/ # drag-ready Ableton bundle (+ reports/)
reports/      # vocals + identify JSON per source
manifests/    # <source_id>.json
midi/
```

---

## Module map

| Command | Module | Notes |
|---------|--------|-------|
| `download` / `fetch` | `youtube/download.py`, `youtube/fetch.py` | yt-dlp MP3; fetch → ingest → **optimal** separate → analyze → identify |
| `analyze` | `analyze.py` | Krumhansl key on harmonic CQT chroma |
| `separate` | `separate.py` | audio-separator / HTDemucs; `cuda_path` before import |
| `separate --optimal` | `separate_pipeline.py` | Demucs 4-stem + Kim Vocal 2 on `other` |
| `separate --fine` | `separate_fine.py` | Kim on `other` → backing_vocals; or 6-stem Demucs |
| Models | `separation_models.py` | `COARSE_4STEM`, `VOCAL_2WAY`, `FULL_6STEM` |
| `sections` | `sections.py` | Foote novelty; energy labels low/mid/high |
| `harvest` | `harvest.py` | Onset one-shots + beat-aligned loops |
| `multisample` | `multisample.py` | pYIN root + repitch kit + `.sfz` |
| `export-ableton` | `export.py` | Copies assets by kind; reports/; no `.als` |
| `vocals` | `vocals.py` | pYIN pitch + autotune_likelihood → reports/ |
| `identify` | `identify.py` | Stem labels + spectral traits → reports/ |
| `generate` | `generate.py` + `generate_music3.py` | ACE-Step via ComfyUI, or Music 3 (isolated `.venv-music3`) |

**Data model:** `SourceManifest` in `manifests/<id>.json`. Asset kinds:
`source, audio, stem, section, oneshot, loop, midi, kit, instrument`.

Resolve paths via `library.resolve_asset_path()` / `library.resolve_audio()` — manifest
paths are relative to `engine/` cwd.

---

## Historical analysis reference (verify against current source sections)

| Track | BPM | Key | Notes |
|-------|-----|-----|-------|
| We Trying to Stay Alive | 99.4 | F major (0.40) | Reliable tempo |
| Saun Di Jhadi | 99.4 | A major (0.28) | Earlier tempo guesses conflicted; use measured backbeat anchors in the Saun remix ledger |
| 9:45 Desi Mix | 99.4 | G minor (0.61) | DJ mix — tempo may drift |
| Chandigarh | 87.6 | F major (0.52) | |

Re-run `analyze <id> --stem other` after separation for sharper key on hooks.

---

## Pipeline status

Current remix status and source inventory supersede the original four-track snapshot below:
[docs/STATUS.md](docs/STATUS.md). Recipe rendering is verified locally; Resolve MCP import is not.

| Area | Status |
|------|--------|
| Recipe remix renderer + review publication | ✅ migrated current DtMF/SF mix; 125 tests passed on 2026-11-04 |
| Core pipeline (analyze, sections, harvest, multisample, export) | ✅ built + tested |
| `separate --optimal` (Demucs + Kim Vocal 2) | ✅ Saun Di verified (~35–40s total) |
| Stems ingested | **4/4** coarse; Saun Di has Kim fine pass |
| HTTP/MCP for pipeline commands | ✅ `api/routes.py` + `daw/mcp/server.py` (`optimal` flag) |
| `studio vocals` + `identify` | ✅ reports in `studio-shared/reports/` + export |
| ComfyUI / `studio generate` | ⏳ sibling install found; need API fixture export (agent when ComfyUI up) |
| MiniMax Music 3 (`--backend music3`) | ⏳ wrapper + isolated venv script; weights not downloaded (~63 GB) |
| RAVE timbre models | ⏳ place `.ts` in `studio-shared/instruments/` |

### Tests

For the React panel, follow [PANEL_QUALITY.md](docs/PANEL_QUALITY.md). Run the client tests, production build and isolated browser checks from `panel/`. Keep stable `data-testid` values and use disposable upload fixtures. Use the existing ComfyUI installation for engine path checks. Never start generation or access personal audio to verify the panel.

```bash
cd engine
uv run ruff check src tests
uv run pytest -q    # use the current result, not a historical test count
```

---

## Conventions

- Lazy-import heavy deps inside command functions.
- Record outputs with `library.add_asset()`.
- Prefer pure-function tests for DSP helpers.
- Do not reimplement separation/transcription — wrap existing libraries.
