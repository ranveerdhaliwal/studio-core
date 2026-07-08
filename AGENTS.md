# studio-core — agent context

Orientation for an AI agent (Cursor) picking up this repo. **Read this first**, then
`PLAN.md` for intent/priorities, `USER_GUIDE.md` for end-user workflows.

**Last updated:** 2026-07-05

---

## What this is

A **local-first toolkit that turns reference songs into playable material** so the user
can jam on a MiniLab keyboard and produce their own tracks (any genre + remixes). It is
**not a DAW** — Ableton is the arrangement/performance surface.

```
Deconstruct → Harvest → Play → Produce
(analyze,      (sections,  (multisample   (export-ableton,
 separate)      harvest)    + timbre)      arrange in Live)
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
2. Run shell with **`required_permissions: ["all"]`** — the sandbox hides `.venv` between
   commands otherwise.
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
ACE-Step fixture. `audio-separator models` FAIL until first `separate` downloads them.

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
| `doctor` | Environment readiness | ml for import checks |
| `ingest <path>` | Normalize to WAV + manifest | no |
| `analyze <id> [--stem X]` | BPM + key + beats | no |
| `separate <id> [--force] [--fine] [--fine-stem other] [--fine-mode vocals\|6stem]` | 4 stems + optional fine pass | **yes** |
| `sections <id> [--stem X] [--force]` | Structural section WAVs | no |
| `harvest <id> [--stem X] [--kind both\|oneshots\|loops] [--force]` | One-shots + loops | no |
| `multisample --from <chop.wav> [--id <id>] [--low C2] [--high C5] [--name kit]` | Keyboard kit | no |
| `export-ableton <id> [--force]` | Drag-ready export folder + reports | no |
| `vocals <id> [--stem vocals]` | Pitch / autotune report JSON | no |
| `identify <id>` | Per-stem layer labels JSON | no |
| `transcribe <id> [--stem X]` | Audio → MIDI | yes |
| `pattern --bpm N --kick …` | MIDI drum/bass pattern | no |
| `generate "prompt"` | ACE-Step loop (ComfyUI) | optional |
| `timbre --input … --model …` | RAVE timbre transfer | timbre extra |
| `serve` | HTTP API + panel | no |

### Standard pipeline per song (copy-paste for agents)

Replace `<ID>` with a source ID from the table above.

```bash
cd engine

# 1. Deconstruct
uv run studio analyze <ID>
uv run studio separate <ID>              # ~25–30s GPU; skip if stems exist unless --force
uv run studio separate <ID> --fine --fine-stem other --force   # backing_vocals from other

# 2. Harvest (cleaner on stems after separate)
uv run studio sections <ID> --stem other --force
uv run studio harvest <ID> --stem other --kind both --force
uv run studio harvest <ID> --stem backing_vocals --kind both --force   # after --fine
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

### Remaining separation (agent todo)

All four reference tracks are separated. Fine pass on Saun Di `other` yields
`backing_vocals`. Batch harvest + export on all four is the current milestone.

### Ingest a new song

```bash
uv run studio ingest "/path/to/song.mp3"
# → prints new source_id; then run the standard pipeline above
```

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
| `analyze` | `analyze.py` | Krumhansl key on harmonic CQT chroma |
| `separate` | `separate.py` | audio-separator / HTDemucs; `cuda_path` before import |
| `separate --fine` | `separate_fine.py` | Re-Demucs on `other` → backing_vocals; or 6-stem |
| `sections` | `sections.py` | Foote novelty; energy labels low/mid/high |
| `harvest` | `harvest.py` | Onset one-shots + beat-aligned loops |
| `multisample` | `multisample.py` | pYIN root + repitch kit + `.sfz` |
| `export-ableton` | `export.py` | Copies assets by kind; reports/; no `.als` |
| `vocals` | `vocals.py` | pYIN pitch + autotune_likelihood → reports/ |
| `identify` | `identify.py` | Stem labels + spectral traits → reports/ |

**Data model:** `SourceManifest` in `manifests/<id>.json`. Asset kinds:
`source, audio, stem, section, oneshot, loop, midi, kit, instrument`.

Resolve paths via `library.resolve_asset_path()` / `library.resolve_audio()` — manifest
paths are relative to `engine/` cwd.

---

## Analysis reference (real runs)

| Track | BPM | Key | Notes |
|-------|-----|-----|-------|
| We Trying to Stay Alive | 99.4 | F major (0.40) | Reliable tempo |
| Saun Di Jhadi | 99.4 | A major (0.28) | Likely **~140–150** in Ableton (half-time read) |
| 9:45 Desi Mix | 99.4 | G minor (0.61) | DJ mix — tempo may drift |
| Chandigarh | 87.6 | F major (0.52) | |

Re-run `analyze <id> --stem other` after separation for sharper key on hooks.

---

## Current status

| Area | Status |
|------|--------|
| Core pipeline (analyze, sections, harvest, multisample, export) | ✅ built + tested |
| `separate` + `--fine` on GPU (WSL, RTX 5070) | ✅ working (~25–30s/track) |
| Stems ingested | **4/4** — all reference tracks separated |
| HTTP/MCP for pipeline commands | ✅ `api/routes.py` + `daw/mcp/server.py` |
| `studio vocals` + `identify` | ✅ reports in `studio-shared/reports/` + export |
| RAVE timbre models | ⏳ place `.ts` in `studio-shared/instruments/` |

### Tests

```bash
cd engine
uv run ruff check src tests
uv run pytest -q    # 49 tests
```

---

## Conventions

- Lazy-import heavy deps inside command functions.
- Record outputs with `library.add_asset()`.
- Prefer pure-function tests for DSP helpers.
- Do not reimplement separation/transcription — wrap existing libraries.
