# studio-core

Local-first toolkit for manually remixing songs and preparing playable samples. Extract stems, arrange a reusable mix recipe, audition the latest MP3, and edit aligned WAV tracks in your DAW.

Mix recipes render editable drafts; live playing and hands-on arrangement happen in a DAW. Resolve is the current mixing target; Windows LMMS keyboard playing was tested.

## Listen to the latest mixes

Open [review/](review/) at the repo root. It contains the latest listening MP3 for each current remix and requested sound demos, with stable names. When delivering a revised mix, replace its copy here so this remains the single folder to check. Keep stems, project files, earlier versions and short pipeline experiments in `engine/studio-shared/`.

Current copies: **Tujhe Dekha Toh x 500 Miles** (voice enters at 0:37, accelerated to the piano), **DtMF x San Francisco** (fixed first vocal entrance, faster San Francisco, longer backing fade, quieter intro accents) and **Saun Di Jhadi x 2Pac** (beat-aligned version). Earlier A/B mixes are preserved under the remix package. These are listening drafts for review. The folder's audio is local and ignored by Git.

## Repeatable remix changes

Edit `engine/recipes/dtmf-san-francisco.json` for the current mix, or copy `two-song.template.json` for another pair. Shared speed, independent levels, fades, pickups and sampled accents replace the chain of one-off scripts. See [the remix workflow](docs/REMIX_WORKFLOW.md).

From `engine/`: `uv run studio remix validate recipes/dtmf-san-francisco.json`, then `uv run studio remix render recipes/dtmf-san-francisco.json --publish`. The agent runs these commands for you. Renders are versioned; only verified output updates `review/`.

## Docs

- **[Free sounds and keyboard kits](docs/SAMPLE_LIBRARY.md)** — sources, restore commands, browsing and MiniLab mapping; no sample subscriptions.

- **[AGENTS.md](AGENTS.md)** — **start here in Cursor**: full command reference, source IDs, agent playbook, pipeline copy-paste.
- **[USER_GUIDE.md](USER_GUIDE.md)** — how to use it + what to ask Cursor.
- **[docs/STATUS.md](docs/STATUS.md)** — what works, what we tried, what is still missing (start here for status).
- **[PLAN.md](PLAN.md)** — original goals and build order. Older than the status doc on Ableton vs LMMS.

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
