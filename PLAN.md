# studio-core — Sample, Play, Produce

Turning reference songs into **playable material** so you can jam on the MiniLab and produce your own tracks — across genres, including remixes.

**Last updated:** 2026-07-16

Current intent: manual remixing of existing songs, laptop-keyboard playing when useful, and no required hardware/DAW purchase. Follow [docs/REMIX_WORKFLOW.md](docs/REMIX_WORKFLOW.md) and [docs/STATUS.md](docs/STATUS.md). Recipe-based rendering and repo-root review delivery now implement the iteration loop. The Ableton/MiniLab-first priorities and tempo guesses below are historical, not current requirements.

---

## The core loop (what this is really for)

> Produce my own finished tracks by **jamming on the MiniLab with sounds sampled from other songs**. That means reverse-engineering those songs, chopping them into pieces, and taking the parts I like. Autotune vocal matching is a nice-to-have, later.

```
Deconstruct  →  Harvest        →  Play              →  Produce
(stems,         (chops, one-      (tuned kits +        (arrange in
 sections,       shots, loops,      neural timbre        Ableton, remix,
 key, tempo)     "take what I       on the MiniLab)      finish the track)
                 like")
```

The engine's job is **not** to be a DAW and **not** to write your songs. Its job is to
turn any reference track into: (a) clean isolated pieces, and (b) **things you can play
with your fingers, in tune, on the keyboard**. Arrangement and performance happen in
Ableton.

**Priorities (from you):**

1. Chop songs into pieces + turn them into **playable keyboard instruments** — the heart.
2. Reverse-engineer / learn how the songs are built (so you can take what you like).
3. Vocal / autotune matching — **later, lower priority.**

**References are both** sample sources (chop the real audio) **and** style targets (recreate
the vibe with your own sounds). Where the music gets made (all Ableton vs. more in the
engine) is still open — current recommendation: **arrange/play in Ableton, let studio-core
be the instrument-maker.**

---

## Reference tracks (the starting sound bank)

These four are here because they have **great sounds worth sampling**. They're the first
sound bank; the workflow generalizes to any genre and to remixing.

Files live at: `/home/ranveer/app/video-app/downloads/`
Ingested to: `engine/studio-shared/audio/` (all 4 ✅)

| Track | Style | Why it's here | Source ID | Stems |
|-------|-------|---------------|-----------|-------|
| We Trying to Stay Alive | Disco-flip hip-hop | Bee Gees groove, hook chops, drum feel | `We_Trying_to_Stay_Alive__hckafT3wE2M__6533fab1` | ✅ |
| Saun Di Jhadi | Punjabi trap + Bollywood | Lata/Bappi hook, 808s, trap drums | `Saun_Di_Jhadi_-_OtaaL__Official_Video___P9bTSWB1cnc__c10d154e` | ✅ |
| 9:45 Desi Mix | Punjabi DJ mix | Vocal + melodic hook material | `9_45__Desi_Mix____DJ_Nick_Dhillon___Prabh___Latest_Punjabi_Songs_Mix_2023__q3qlOdxW0oI__ab8359a6` | ✅ |
| Chandigarh | Punjabi pop | Vocal reference, melodic parts | `Chandigarh__Full_Video__Pardeep_Sran___Sukh_Lotey___Gauri_Virdi___Punjabi_songs___Punjabi_Songs__oi_iKzfPcnc__6b8b636c` | ✅ |

---

## What studio-core does today (verified in code)

| Capability | Command | Status |
|------------|---------|--------|
| Ingest audio/video → WAV + manifest | `studio ingest <path>` | ✅ done for all 4 |
| Tempo + beat grid | `studio analyze <id>` | ✅ done (BPM + beats) |
| **Key / scale detection** | `studio analyze <id>` | ✅ |
| **Section splitting** | `studio sections <id>` | ✅ |
| **One-shot + loop harvest** | `studio harvest <id>` | ✅ |
| **Playable keyboard kit** | `studio multisample --from <chop>` | ✅ |
| **Ableton export folder** | `studio export-ableton <id>` | ✅ |
| 4-stem + Kim fine (`--optimal`) | `studio separate <id> --optimal` | ✅ GPU; Saun Di Kim-verified |
| Vocals / identify reports | `studio vocals` / `identify` | ✅ |
| Audio → MIDI | `studio transcribe <id> --stem …` | ✅ code + ml env |
| MIDI drum/bass patterns | `studio pattern …` | ✅ |
| Loop generation (ComfyUI) | `studio generate "…"` | ⏳ needs API fixture from sibling ComfyUI |
| Full-song gen (Music 3) | `studio generate --backend music3` | ⏳ wrapper ready; isolated venv + ~63 GB weights not downloaded |
| Timbre transfer (RAVE) | `studio timbre …` | code exists, needs models |
| HTTP API + MCP bridge | `studio serve`, `daw/mcp/` | ✅ includes optimal/fine/harvest/export |

**Stems make harvest/sections cleaner** — run `separate` first, then target `--stem other`
for hooks. Commands and agent playbook: `AGENTS.md`, user how-to: `USER_GUIDE.md`.

### ML environment (one-time — done)

```bash
sudo apt-get update && sudo apt-get install -y build-essential
cd engine && uv lock && uv sync --extra ml --extra dev
uv run studio doctor   # expect 16/20; ML imports + PyTorch CUDA must pass
```

Pins: `numpy<2` (TensorFlow), `onnx<1.19` (Kim), `torch>=2.12,<2.13` (2.13 segfaulted on this 5070/WSL).
`onnxruntime-gpu` (audio-separator). WSL GPU: RTX 5070, CUDA via PyTorch **2.12.1+cu130**. Models download to `/tmp/audio-separator-models/` on first run.

**Not built yet:** ACE-Step API fixture for `studio generate` (ComfyUI sibling install ready).
Music 3 CLI/API backend is stubbed; first real gen needs `scripts/setup_music3.py --download`.

---

## Analysis so far (real output)

### Tempo / beats (`studio analyze`)

| Track | Duration | Detected BPM | Notes |
|-------|----------|--------------|-------|
| We Trying to Stay Alive | 3:12 | **99.4** | Matches known ~99 BPM. Reliable. |
| Saun Di Jhadi | 2:54 | 99.4 | **Likely half-time** — trap feel ~**140–150 BPM**. Verify in Ableton. |
| 9:45 Desi Mix | 2:29 | 99.4 | DJ mix — tempo may drift. |
| Chandigarh | 2:43 | **87.6** | Reasonable for Punjabi pop. |

### Key / scale (`studio analyze`, real run 2026-07-04)

Whole-song estimate (Krumhansl-Kessler on harmonic CQT chroma). Confidence is low-ish on
dense full mixes — expected; per-section and per-stem key (after `separate`/`sections`) will
be sharper and is what we'll actually tune samples to.

| Track | Key | Confidence |
|-------|-----|------------|
| We Trying to Stay Alive | **F major** | 0.40 |
| Saun Di Jhadi | **A major** | 0.28 (low — verify on the isolated hook) |
| 9:45 Desi Mix | **G minor** | 0.61 |
| Chandigarh | **F major** | 0.52 |

### Song background (research)

**We Trying to Stay Alive** (Wyclef, 1997) — samples Bee Gees "Stayin' Alive"; Audio Two
"Top Billin'" drums; disco flip + hip-hop drums + layered rap.

**Saun Di Jhadi** (OtaaL, 2024) — built on "Thoda Resham Lagta Hai" (1981, Lata/Bappi);
same lineage as Truth Hurts "Addictive". Bollywood hook + trap drums + Punjabi rap.

**9:45 Desi Mix / Chandigarh** — Punjabi vocal + melodic references.

---

## Gaps (core loop vs. what exists)

| The loop needs | Today | Gap |
|----------------|-------|-----|
| Isolated pieces to sample | 4-stem + Kim fine (`--optimal`) | ✅ Saun Di; re-run optimal on other 3 |
| Finer splits (hook vox vs synth) | Kim on `other` → `backing_vocals` | ✅ via `--optimal` / `--fine` |
| "Take what I like" — sections/one-shots/loops | `sections`, `harvest` | ✅ built — run per-stem after separate |
| Know the **pitch/key** of a chop | `analyze` key | ✅ closed |
| Turn a chop into a **playable keyboard instrument** | `multisample` | ✅ built |
| Play new melodies in a sampled timbre | `timbre` (needs RAVE models) | Medium |
| Fast one-drag import into Ableton | `export-ableton` | ✅ |
| Match my own vocal autotune | `studio vocals` report | ✅ heuristic report (not a retuner) |

---

## Build order (revised around the core)

### P0 — Stems on all four tracks  ·  ✅ done (2026-07-05)
All four reference tracks have vocals/drums/bass/other stems (~24–30s GPU each).

### P1 — Key / scale detection  ·  ✅ done
`studio analyze <id>` reports **BPM + key + confidence**. Runs locally (librosa, no ML).

### P1 — Harvest: sections + one-shots + loops  ·  ✅ done
`studio sections` (novelty segmentation → per-section WAVs, energy-tagged) and
`studio harvest` (transient one-shots + tempo-locked bar loops). Both run on the full mix or a
stem. Verified on all four tracks.

### P1 — Keyboard-instrument maker  ·  ✅ `multisample` done · `timbre` needs models
- `studio multisample --from <chop>`: auto-detects the chop's root pitch, repitches it across
  the keyboard (tuned zones), writes per-note WAVs + an `.sfz` + load instructions.
- `timbre` (existing): neural path for playing *new* melodies in the sampled character
  (needs RAVE models; quality varies; best on clean isolated source).

### P2 — Fast Ableton drop-in  ·  ✅ `studio export-ableton` done
One folder per song under `exports/<id>/`: stems, sections, one-shots, loops, kits, MIDI, plus
a README with BPM + key + contents. (`.als` generation intentionally skipped — gzipped XML.)

### P3 — Vocal / autotune analysis  ·  ✅ `studio vocals` done
Pitch snap ratio, vibrato depth, autotune-likelihood JSON in `reports/` + export.
Not a retuner — informational for Ableton workflow.

---

## Realistic limits (so we don't over-promise)

- **Playable instrument from a mix:** easy path = repitch one clean chop across keys
  (Simpler-style). A *true* multisampled instrument (many real pitches) needs a clean,
  sustained, isolated note — dense mixes rarely give that. Neural timbre fills the gap but
  varies in quality.
- **Perfect per-instrument isolation** on dense mixes isn't realistic; 4–6 stems + manual
  EQ/chops is the practical ceiling.
- **BPM** can halve/double on trap and DJ mixes — always verify in Ableton.
- **Sample clearance** — fine for personal learning/production; cleared releases need rights
  on the underlying samples.

---

## Environment checklist

| Check | Where | Status |
|-------|-------|--------|
| ffmpeg | PATH | ✅ |
| uv + Python 3.11, `uv sync --extra ml --extra dev` | `engine/` | ✅ |
| build-essential (for diffq) | system | ✅ |
| PyTorch CUDA (RTX 5070, WSL2) | `studio doctor` | ✅ |
| analyze / sections / harvest / multisample / export | core env | ✅ |
| `separate` on GPU | ml env | ✅ ~25–30s/track |
| audio-separator models | `/tmp/audio-separator-models/` | ✅ after first run |
| RAVE models (`timbre`) | `studio-shared/instruments/` | optional |
| ComfyUI (`generate`) | `/home/ranveer/app/ComfyUI-setup/ComfyUI` :8188 | ⏳ install found; export API fixture when running |
| Music 3 | isolated `engine/.venv-music3` + ~63 GB weights | ⏳ wrapper; no download yet |

---

## Next steps

**Agent / Cursor (immediate):**

1. `--optimal` on remaining 3 tracks (We Trying / 9:45 / Chandigarh) if stems need Kim fine.
2. When ComfyUI may run: export ACE-Step API fixture → wire `studio generate`.
3. Music 3: `python scripts/setup_music3.py` then `--download` when you want a 30s GPU smoke.
4. Place RAVE `.ts` models for `timbre` when ready.

**Build status:**

| Priority | Module | Status |
|----------|--------|--------|
| — | `analyze` / `sections` / `harvest` / `multisample` / `export` | ✅ |
| — | `separate --optimal` (Demucs + Kim) | ✅ Saun Di |
| — | HTTP/MCP + `vocals` / `identify` | ✅ |
| 1 | Optimal separate on other 3 tracks | ⏳ next |
| 2 | ACE-Step fixture + `studio generate` smoke | when ComfyUI up |
| 2b | Music 3 30s offload smoke on 5070 | after ~63 GB download |
| later | RAVE timbre models | pending |

---

## Commands cheat sheet

All commands run from `engine/`. See `AGENTS.md` for the full agent playbook.

```bash
cd engine

# Per song
uv run studio analyze <source_id>
uv run studio separate <source_id>              # GPU; add --force to redo
uv run studio sections <source_id> --stem other --force
uv run studio harvest <source_id> --stem other --kind both --force
uv run studio multisample --from <chop.wav> --id <source_id> --name my_kit
uv run studio export-ableton <source_id> --force

# New song
uv run studio ingest "/path/to/song.mp3"

# Optional
uv run studio transcribe <source_id> --stem bass
uv run studio pattern --bpm 140 --kick 1,5,9,13 --snare 5,13 --hihat 16th
uv run studio generate "caption" --backend music3 --lyrics-file lyrics.txt --duration 30 --ingest
```

## Related docs

- `AGENTS.md` — **Cursor agent playbook** (commands, source IDs, pipeline, env)
- `USER_GUIDE.md` — user-facing how-to + what to ask Cursor
