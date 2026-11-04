# studio-core — how to use it

Use existing songs to make your own remixes, or turn short samples into playable
instruments. **Last updated:** 2026-11-04.

Ask the agent for changes in ordinary language; you do not need to run commands.
Listen to the latest finished drafts in **[review/](review/)** at the repo root.

The current mixing workflow is documented in **[docs/REMIX_WORKFLOW.md](docs/REMIX_WORKFLOW.md)**.
It covers editing a reusable recipe, keeping words in place while changing speed/fades,
getting cleaner vocals, adding sampled accents, and importing aligned WAVs into Resolve.
Windows LMMS keyboard playing/recording was tested. Buying a keyboard or Ableton is optional.

For the current song, the agent edits `engine/recipes/dtmf-san-francisco.json` and runs
`studio remix render ... --publish`; the same review filename is updated only after checks pass.
Examples: “backing up 1dB,” “another 3% faster,” “longer musical fade without moving the first
words,” or “add a quiet sample before the drop.” Existing source/harvest commands remain below.

---

## Quick reference — the four reference tracks

| Track | Source ID | Stems |
|-------|-----------|-------|
| We Trying to Stay Alive | `We_Trying_to_Stay_Alive__hckafT3wE2M__6533fab1` | ✅ |
| Saun Di Jhadi | `Saun_Di_Jhadi_-_OtaaL__Official_Video___P9bTSWB1cnc__c10d154e` | ✅ |
| 9:45 Desi Mix | `9_45__Desi_Mix____DJ_Nick_Dhillon___Prabh___Latest_Punjabi_Songs_Mix_2023__q3qlOdxW0oI__ab8359a6` | ✅ |
| Chandigarh | `Chandigarh__Full_Video__Pardeep_Sran___Sukh_Lotey___Gauri_Virdi___Punjabi_songs___Punjabi_Songs__oi_iKzfPcnc__6b8b636c` | ✅ |

All files live under `engine/studio-shared/`. Ask Cursor to run commands — you don't need
to type them yourself unless you want to.

---

## Setup (one-time — done on your machine)

```bash
cd engine
sudo apt-get update && sudo apt-get install -y build-essential
uv lock && uv sync --extra ml --extra dev
uv run studio doctor    # 16/20 pass is fine; ML imports + PyTorch CUDA should pass
```

**GPU:** WSL2 + RTX 5070. Separation uses CUDA (~25–30 seconds per song). TensorFlow
(basic-pitch/transcribe) may still log "no cuda drivers" — that's OK for now; separation
uses PyTorch, not TensorFlow.

---

## The workflow

```
ingest → analyze → separate → sections → harvest → multisample → export-ableton → Ableton
```

| Step | What you get |
|------|----------------|
| **analyze** | BPM, musical key, beat grid |
| **separate** | vocals / drums / bass / other WAVs |
| **sections** | Song split into chunks (intro, hook, drop…) by energy |
| **harvest** | One-shot hits + tempo-locked loops |
| **multisample** | Playable keyboard kit from any chop |
| **export-ableton** | One folder to drag into Live |

Add `--force` to redo any step.

---

## Commands (for Cursor or terminal)

Always run from `engine/`:

```bash
cd engine
```

### New song

```bash
uv run studio ingest "/path/to/song.mp3"
# → copy the printed Source ID for everything below
```

### Analyze

```bash
uv run studio analyze <ID>
uv run studio analyze <ID> --stem other    # sharper after separation
```

Example output: `BPM: 99.4`, `Key: A major (conf 0.28)`.

### Separate (vocals / drums / bass / other)

```bash
uv run studio separate <ID>
uv run studio separate <ID> --optimal --force   # Demucs 4-stem + Kim Vocal 2 on other
uv run studio separate <ID> --force        # redo coarse only
```

**Prefer `--optimal`** for new tracks (two automatic passes):

1. **HTDemucs** (`htdemucs_ft`) → `vocals` / `drums` / `bass` / `other`
2. **Kim Vocal 2** on `other` → `backing_vocals` + `other_instrumental`

```bash
uv run studio separate <ID> --optimal --force
# Coarse only:
uv run studio separate <ID> --force
# Fine only (Kim on existing other stem):
uv run studio separate <ID> --fine --fine-stem other --force
# Full 6-stem Demucs on the mix (guitar, piano, …):
uv run studio separate <ID> --fine --fine-mode 6stem --force
```

Output: `studio-shared/stems/<ID>/` (coarse) and `…/fine_other/` (Kim).
First run downloads models to `/tmp/audio-separator-models/`.

### Vocals analysis (pitch / autotune likelihood)

```bash
uv run studio vocals <ID> --stem vocals
```

Report: `studio-shared/reports/<ID>_vocals.json` — copied into export `reports/vocals.json`.

### Identify (layer labels)

```bash
uv run studio identify <ID>
```

Labels each stem (`lead vocals`, `backing vocals / hook vox`, `drums`, …) with confidence.
Report: `studio-shared/reports/<ID>_identify.json` — also in export `reports/identify.json`
and via HTTP `GET /api/sources/<ID>/identify`.

### Sections

```bash
uv run studio sections <ID>
uv run studio sections <ID> --stem other   # hook/melodic stem only
```

Output: `studio-shared/sections/<ID>/full/00_low.wav`, `01_high.wav`, …

### Harvest

```bash
uv run studio harvest <ID> --kind both
uv run studio harvest <ID> --stem drums --kind oneshots
uv run studio harvest <ID> --stem other --bars 4
```

- **One-shots:** `studio-shared/oneshots/<ID>/…/oneshot_00.wav` (hits, chops, stabs)
- **Loops:** `studio-shared/loops/<ID>/…/loop_2bar_99bpm_00.wav` (beat-aligned)

### Multisample (MiniLab kit)

```bash
uv run studio multisample \
  --from studio-shared/oneshots/<ID>/other/oneshot_01.wav \
  --id <ID> --low C2 --high C4 --name my_hook_kit
```

Output: `studio-shared/instruments/my_hook_kit/` — one WAV per key + `.sfz` + README.

### Export for Ableton

```bash
uv run studio export-ableton <ID>
```

Output: `studio-shared/exports/<ID>/` with stems, sections, loops, kits, and `README.txt`
(BPM, key, what's inside).

### Bonus: MIDI pattern

```bash
uv run studio pattern --bpm 140 --kick 1,5,9,13 --snare 5,13 --hihat 16th
```

### Generate a new AI song (Music 3)

Music 3 writes a **new mixed song** from a style caption + lyrics. It does **not** load
your SFZ kits, and it cannot mash drums from one track with vocals from another.

```bash
uv run studio generate "Genre: punjabi pop. BPM: 140. Male vocal, dhol, synth bass." \
  --backend music3 --lyrics-file lyrics.txt --duration 30 --ingest --force
# → copy source_id, then separate --optimal → harvest → export-ableton
```

**Sample an existing song into Ableton:** `ingest` / `fetch` that file — do not feed it
to Music 3. Then the usual stem/harvest/export path.

ACE-Step (`studio generate "…"` with no `--backend`) is still the ComfyUI loop path
(needs the API fixture).

See `engine/src/studio_core/music3/README.md`.

---

## Example: full pass on Saun Di Jhadi

Source ID: `Saun_Di_Jhadi_-_OtaaL__Official_Video___P9bTSWB1cnc__c10d154e`

```bash
cd engine
ID=Saun_Di_Jhadi_-_OtaaL__Official_Video___P9bTSWB1cnc__c10d154e
uv run studio analyze "$ID"
uv run studio separate "$ID" --optimal --force
uv run studio sections "$ID" --stem other --force
uv run studio harvest "$ID" --stem backing_vocals --kind both --force
uv run studio harvest "$ID" --stem other --kind both --force
uv run studio vocals "$ID" --stem vocals
uv run studio identify "$ID"
uv run studio export-ableton "$ID" --force
```

Listen to `stems/…/fine_other/*_(Vocals)_Kim_Vocal_2.wav` for the repeating hook vox.

For manual arranging, use the measured beat grid for the actual section. Earlier notes
guessed 140–150 BPM for Saun; the subsequent remix used measured backbeat alignment.
Do not treat an earlier analyzer value or a genre-based guess as a verified tempo.

---

## Playing on the MiniLab

The piano test's 25 keys are already assigned in its SFZ map. Load it in an
SFZ-compatible plugin on a MIDI track, select the controller input and arm/monitor.
Alternatively, load the single tuned WAV in Simpler and calibrate its tuning once.
Use WAVs for playing; MP3s are audition copies. MiniLab hardware testing is pending;
the user said the test notes sound okay on 2026-11-04.

See [Free sounds and keyboard kits](docs/SAMPLE_LIBRARY.md) for mapping, the source
directory, local browser and verify/restore commands. No paid sample subscriptions.

---

## Good to know

- **Tempo:** confirm recurring drum attacks in the actual source; earlier Saun tempo guesses conflicted.
- **Key confidence** is low on full mixes; use `--stem other` or `--stem vocals` after
  separation for better reads.
- **Doctor 16/20** is normal. Optional fails: ComfyUI, RAVE, ACE-Step fixture, Music 3.
- **Re-run with `--force`** to overwrite previous output.
- **Sampling** for learning/personal use is fine; commercial releases need clearance.

---

## What to ask Cursor

Examples:

- "Separate the remaining two reference tracks"
- "Harvest one-shots from Saun Di Jhadi drums stem"
- "Build a multisample kit from the Bollywood hook in `other`"
- "Export Wyclef for Ableton"
- "Generate a 30s Music 3 sketch with these lyrics, ingest it, export to Ableton"
- "Sample this YouTube track into Ableton" (fetch — not Music 3)
- "Analyze key on Saun Di Jhadi vocals stem"

See `AGENTS.md` for the full agent playbook and `PLAN.md` for goals and roadmap.
