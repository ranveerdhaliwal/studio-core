# Keyboard instrument sounds (sax & short tones)

**Status:** `noted`  
**Last updated:** 2026-07-17

## Why we care

Goal: jam on MiniLab with instrument tones (e.g. saxophone) to find melodies — not full songs.
studio-core already turns **song chops** into kits via `multisample`; this covers **instrument libraries**
and **AI one-shot/tone generation** as complementary paths.

## Free sound packs (prefer for real instruments)

Real multisampled sax sounds playable across the keyboard — no generation needed:

| Pack | License | Notes | Link |
|------|---------|-------|------|
| [MTG Solo Sax](https://github.com/sfzinstruments/MTG.SoloSax) | CC-BY-4.0 | Soprano/alto/tenor/baritone SFZ | Freesound MTG packs programmed as SFZ |
| [Weresax](https://github.com/sfzinstruments/karoryfer.weresax) | CC0 | Alto sax, Sforzando | Karoryfer |
| [Bear Sax](https://github.com/sfzinstruments/karoryfer.bear-sax) | CC0 | Baritone 1926 Conn | Karoryfer |
| [SFZ Instruments woodwinds](https://sfzinstruments.github.io/woodwinds/) | varies | Index of free woodwind SFZs | Hub |

**How to play:** load `.sfz` in Ableton (via Sampler / 3rd-party SFZ host) or **Plogue Sforzando** (free) on a MIDI track with MiniLab.

Also: Ableton Live’s own instruments, Spitfire LABS (free), VSCO2 Community, etc.

## What we already have in studio-core

| Path | Best for |
|------|----------|
| `studio harvest` → `multisample` | One sustained note/chop from a stem → repitched keyboard kit + `.sfz` |
| `studio timbre` (RAVE) | Re-render a melody in another timbre — needs `.ts` models in `instruments/` |
| `studio generate` (ACE-Step) | Short loops / musical phrases — not a full sax instrument yet |

## ComfyUI (sibling install) — AI tones

Already present under `/home/ranveer/app/ComfyUI-setup/ComfyUI/blueprints/`:

- `Audio Generation (Stable Audio 3 Medium).json` / `…Base.json` — text → short audio clips
- `Text to Audio (ACE-Step 1.5).json` — longer musical generation

**Good use for keyboard kits:** prompt for a **single sustained saxophone note** (or a few pitches), export WAV, then:

```bash
uv run studio multisample --from <note.wav> --low C2 --high C5 --name sax_kit
```

**Less good:** asking ACE-Step for a full sax solo and expecting a playable instrument — that yields phrases, not a mapped kit.

Local LLMs: useful for writing prompts / picking articulations; they don’t synthesize audio by themselves. Audio still comes from ComfyUI (Stable Audio / ACE-Step) or packs.

## Recommended workflow (saxophone)

1. **Fastest / best quality:** download MTG Solo Sax or Weresax → play in Sforzando / Ableton.
2. **From your own material:** separate a track with sax → harvest a clean sustain → `multisample`.
3. **AI custom tone:** Stable Audio in ComfyUI → one clean note → `multisample` into a kit.
4. **Later:** RAVE models for “play any MIDI line in this sax character.”

## What to do later

- [ ] Optional: document ingest of SFZ packs into `studio-shared/instruments/`
- [ ] When ComfyUI up: smoke Stable Audio → one-note → `multisample`
- [ ] Place RAVE `.ts` models if neural timbre path is wanted
