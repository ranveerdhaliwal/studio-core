# studio-core

Local-first, AI-assisted music studio toolkit. Produces materials (stems, loops, MIDI, timbre transfers) for drag-and-drop into your DAW.

**Not a DAW** — Ableton (or your DAW of choice) is the arrangement layer.

## Docs

- **[AGENTS.md](AGENTS.md)** — **start here in Cursor**: full command reference, source IDs, agent playbook, pipeline copy-paste.
- **[USER_GUIDE.md](USER_GUIDE.md)** — how to use it + what to ask Cursor.
- **[PLAN.md](PLAN.md)** — goals, gaps, build order, per-track status.

**Typical use:** ask Cursor to run `studio` commands (separate, harvest, export) — you don't need to type them manually. All commands run from `engine/` with `uv run studio …`.

## How AI fits in

There are a few separate layers. Don't conflate them:

| Layer | What it is | When you need it |
|-------|------------|------------------|
| **Cursor / chat (Claude, Gemini, etc.)** | Your AI assistant for *any* task — arrange in Ableton, chain engine jobs, explain workflows, write MIDI ideas | Always, if you want chat help. Set API keys in **Cursor Settings → Models**. No keys in this repo. |
| **MCP servers** | How Cursor *talks to* Ableton and the engine (`ableton-mcp`, optional `daw/mcp/`) | When you want "separate this song" or "add horns every other beat" from chat |
| **ComfyUI + ACE-Step** | Local **audio generation** — text prompt → loop file | Generate loops only. Optional. |
| **MiniMax Music 3** | Local **full-song** gen (text + lyrics → mix) | `studio generate --backend music3`. Isolated venv; weights optional until you generate. |

**ComfyUI is not the brain of this app.** It's one backend for one feature (`studio generate`). Stem separation, transcription, patterns, timbre, ingest — all run without ComfyUI and without any LLM.

**You do not need a local LLM.** The plan never required one. Use Cursor with Claude, Gemini, or whatever model you've configured. The engine exposes tools (CLI + HTTP + MCP); the model you pick in Cursor decides how to use them.

### Typical setup

1. **Cursor** — your main AI surface. Add MCP servers in Cursor settings:
   - `ableton-mcp` — control Ableton (tracks, clips, tempo, MIDI)
   - `studio-core` engine MCP (optional) — trigger ingest/separate/generate from the same chat
2. **Engine** — `studio serve` on your Windows box (heavy audio/ML)
3. **Panel** — browser UI for upload/stems/generate (no AI required)
4. **ComfyUI** — only if you use ACE-Step generate loops locally
5. **Music 3** — only if you generate full songs (`--backend music3`); isolated venv, not the core engine

### What runs without API keys

- Full panel (upload, stems, patterns)
- All CLI commands except `generate` (ACE-Step needs ComfyUI; Music 3 needs its own venv + weights) and `timbre` (needs RAVE models)
- `studio doctor` — ComfyUI / Music 3 checks fail gracefully; other checks still run

### Optional: direct LLM APIs in the engine

Not built yet. If you want the **panel** or **engine** to call Claude/Gemini directly (e.g. an in-app chat), that would be a separate module reading `ANTHROPIC_API_KEY` / `GOOGLE_API_KEY` from `.env`. Today, **Cursor + MCP is the supported path** for model-assisted workflows.

## Quick start

```bash
cd engine
cp .env.example .env   # edit STUDIO_SHARED_ROOT
uv sync --extra ml --extra dev
uv run studio doctor    # optional fails (ComfyUI, Music 3, ACE-Step fixture) are expected
```

### Optional: MiniMax Music 3 (full-song generate)

Does **not** go into the core venv. Weights (~63 GB) are not in git — download only when you want to generate.

```bash
cd engine
python scripts/setup_music3.py              # isolated .venv-music3 + pip (no weights)
python scripts/setup_music3.py --download   # later: ~63 GB into studio-shared/models/

uv run studio generate "Genre: … BPM: … Vocals: … Arrangement: …" \
  --backend music3 --lyrics-file lyrics.txt --duration 30 --ingest --force
```

Then run the usual pipeline on the printed `source_id` (`separate --optimal`, harvest, `export-ableton`). Full notes: [engine/src/studio_core/music3/README.md](engine/src/studio_core/music3/README.md).

## Layout

| Path | Purpose |
|------|---------|
| `engine/` | Python engine (FastAPI + CLI) |
| `panel/` | Companion web UI (Vite + React) |
| `daw/` | DAW bridge + MCP docs |

## Phases

Build is complete. Run `studio doctor` on your GPU machine, then exercise workflows as hardware/services come online.
