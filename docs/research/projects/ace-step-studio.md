# ACE-Step Studio (timoncool)

**Status:** `reviewed`  
**Links:** [GitHub](https://github.com/timoncool/ACE-Step-Studio) · upstream [ACE-Step 1.5](https://github.com/ace-step/ACE-Step-1.5) · UI lineage [ace-step-ui](https://github.com/fspecii/ace-step-ui)  
**Local peek:** `/tmp/ACE-Step-Studio-peek` (shallow clone for review; not a project dependency)

## Why we care

Local “Suno at home” stack: full songs + covers + stems + video. Overlaps our optional
`studio generate` / ComfyUI ACE-Step path — but it’s a **full product**, not a small lib
to vendor into studio-core. Useful as (a) a reference for ACE-Step APIs, (b) a sidecar
app for song generation, (c) inspiration for cover/repaint workflows we might call later.

## What it is

Portable Windows-first studio (Pinokio also for Linux):

| Layer | Role |
|-------|------|
| Express `:3001` | Web UI + API, spawns/monitors Python |
| Gradio/FastAPI `:8001` | ACE-Step 1.5 DiT + 5Hz LM pipeline |
| Models | XL Turbo / SFT / BF16 (≥12 GB VRAM; 20+ recommended) |

Features relevant to us:

- Full song gen (lyrics, style, BPM/key metadata)
- **Cover / repaint / reference audio** (melody-preserving transforms)
- **Stem extraction** (Demucs — same family we already wrap)
- AudioMass editor, karaoke LRC, music-video exporter
- LoRA load/train, model merge, BF16 convert
- Optional OpenRouter lyrics + Pollinations covers (off by default)

## Overlap with studio-core

| Their feature | Our equivalent | Verdict |
|---------------|----------------|---------|
| Demucs stems | `studio separate --optimal` | **Skip** — we already have GPU Demucs + Kim |
| Full song gen | `studio generate` + ComfyUI ACE-Step blueprint | **Compete / complement** — don’t fork their UI |
| Cover / repaint | none yet | **Interesting later** — if we want “restyle this stem” |
| Reference audio | none | Same as cover path |
| AudioMass / video studio | Ableton is our DAW | **Skip** — out of scope |
| LoRA training | none | **Deferred** — style personalization after generate works |

## What to adopt (if anything)

**Do not** merge ACE-Step Studio into music-app (portable Windows bundle, separate ports,
full React+SQLite app, 12–20+ GB VRAM for XL).

**Do consider:**

1. **Sidecar use** — run ACE-Step Studio (or raw ACE-Step 1.5) when you want full songs;
   drop WAVs into `studio ingest` → separate → harvest → MiniLab kits.
2. **API notes for our generate path** — their Gradio `generation_wrapper` + `/v1/init`
   model switch is a clearer native ACE-Step API than inventing ComfyUI node IDs. When
   ComfyUI fixture is painful, calling ACE-Step’s Gradio/FastAPI directly is Plan B.
3. **Cover mode as a future command** — e.g. `studio cover --from <ref.wav> --style "…"`
   wrapping ACE-Step cover, then our harvest pipeline. Not now.
4. **Keep ComfyUI Stable Audio** for short instrument tones; ACE-Step Studio for
   songs/covers — matches “free packs + stems first” for keyboard play.

## Fit with keyboard / sax plan

User choice: free SFZ packs + harvested stems first. ACE-Step Studio does **not** replace
that — it generates full performances. Use it when you want AI *songs or covers* to chop,
not as the primary sax instrument source.

## What to do later

- [ ] Smoke ACE-Step Studio or ACE-Step 1.5 Gradio on WSL when VRAM free (after Ableton jam path is solid)
- [ ] If `studio generate` via ComfyUI stays awkward: try Gradio client → `generation_wrapper`
- [ ] Optional: research cover/repaint → ingest handoff as a thin CLI wrapper
- [ ] Do **not** duplicate Demucs from their Audio Tools

## Assumptions

- Their install is Windows-oriented (`*.bat`); WSL/Linux via Pinokio or manual ACE-Step 1.5.
- RTX 5070 has enough VRAM for Turbo/BF16; XL SFT may need offload.
