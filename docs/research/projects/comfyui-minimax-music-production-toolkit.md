# ComfyUI MiniMax Music Production Toolkit

**Status:** `reviewed`  
**Last updated:** 2026-09-04  
**Links:** [GitHub](https://github.com/jplenio/ComfyUI-MiniMax-Music-Production-Toolkit) · [demo gallery](https://jplenio.github.io/ComfyUI-MiniMax-Music-Production-Toolkit/)  
**Upstream model:** [MiniMax-Music3](https://huggingface.co/MiniMaxAI/MiniMax-Music3) (see [minimax-music3.md](minimax-music3.md))

Independent community ComfyUI pack (v2.0.0, MIT). Author: Johannes Plenio. Not affiliated with MiniMax. No model weights in the repo.

## Why we care

This is the most complete **“Music 3 → release files”** workflow on GitHub: structured prompts, local LLM captioning, FlashSR bandwidth extension, declip/shimmer repair, LUFS/true-peak, FLAC/MP3, FLUX.2 cover art, production JSON.

It is a **finished-track factory**. It is **not** a one-shot / note / clip morpher for Ableton. That is the mismatch with the user’s actual goal (invent a sound you cannot find, or reshape a note/clip and drop it back into the DAW).

## What it is

```text
Structured prompt + optional llama.cpp LLM
        ↓
MiniMax Music 3  (full mix, 32 kHz)
        ↓
Declip → FlashSR hybrid → HF shimmer repair → LUFS/TP
        ↓
Release FLAC / MP3 + FLUX.2 cover + production JSON
```

| Piece | Role |
|-------|------|
| `MiniMaxStructuredPromptV20` | Genre, BPM, key, lyrics density, voice, length + free-text |
| Bundled prompt library | 62 genre files (house, EDM, jazz, folk, …) with YAML metadata |
| `MiniMaxLLMChat` | llama.cpp GGUF in-process; parses `[Caption]` `[Lyrics]` `[Title]` `[Image_Prompt]` |
| MiniMax Music 3 node | Text + lyrics → stereo mix |
| Declip / FlashSR / HF repair | Fix Music 3 mix weaknesses (clipping, missing HF, smeared cymbals) |
| Static LUFS / true-peak | Release loudness, no compressor riding |
| FLUX.2 cover branch | Square album art |
| Production JSON | Seeds, prompts, tags, artifact paths |

FlashSR inference code is **bundled**; weights auto-download. MiniMax / FLUX.2 weights are gated — not auto-downloaded.

## Overlap with studio-core

| Their feature | Our equivalent | Verdict |
|---------------|----------------|---------|
| Full-song gen | `studio generate --backend music3` | We already wrap Diffusers/SGLang; don’t vendor their Comfy graph |
| Structured BPM/key prompts | Prompt text + `studio analyze` after ingest | Steal **prompt library / caption schema**, not the nodes |
| FlashSR / declip / shimmer | none | **Interesting later** as optional mix polish *after* Music 3, before harvest — not a sampler |
| LUFS / FLAC / ID3 / cover art | `export-ableton` WAV folder + README | **Skip** — Ableton is the release surface |
| llama.cpp in Comfy | Cursor (this chat) writes captions | **Skip** — we already decided no in-engine LLM |
| Stem split / harvest / SFZ | `separate --optimal`, `harvest`, `multisample` | **They don’t do this** |
| Take a WAV note/clip and restyle it | `timbre` (RAVE, needs models); ACE-Step cover later | **They don’t do this** — Music 3 open weights have no audio-in |

## Fit with the DAW sound-design goal

User job: *make a sound I cannot find, or change a note/clip, then put it in Ableton.*

| Job | Toolkit? |
|-----|----------|
| Invent a **unique one-shot or instrument tone** | Indirect only: generate a whole song, then we would still need `separate` + `harvest` |
| Morph **this sax note / this 2-bar chop** | No. No reference-audio input on local Music 3; FlashSR enhances the *mix*, it does not restyle a sample |
| Drop files into Ableton | Their output is mastered album files, not Simpler/Sampler kits |

Do **not** install this pack as the studio-core generate path. ComfyUI remains an optional ACE-Step / Stable Audio sidecar.

## What to steal later (if Music 3 songs get used)

1. Prompt metadata block (Genre / Tempo / Key / Voice / Length) and the production system prompt’s “avoid smear-prone metallic HF” guidance.
2. Optional FlashSR hybrid as a **post-generate** step on Music 3 WAVs before ingest — isolated extra, not core venv.
3. Nothing else (covers, LUFS, JSON album pipeline, llama.cpp).

## What not to do

- Don’t clone this into `engine/` or the sibling ComfyUI as the default Music 3 runner.
- Don’t treat FlashSR as “take my drum hit and make it fatter” — it is bandwidth extension on a full mix.
- Don’t download Music 3’s ~63 GB weights just to get one-shots; Stable Audio / harvest / SFZ packs are the right tools.

## First experiment (only if we already generate Music 3 songs)

Take one 30s Music 3 WAV from `studio generate --backend music3`. Compare dry ingest vs FlashSR-then-ingest on harvested drums/other. Judge whether HF repair helps Simpler one-shots or just makes the mix louder/brighter. Skip until weights exist.
