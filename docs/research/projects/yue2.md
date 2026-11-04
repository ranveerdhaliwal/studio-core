# YuE2 (m-a-p/YuE2-3B)

**Status:** `reviewed`\
**Last updated:** 2026-09-27\
**Links:** [Hugging Face](https://huggingface.co/m-a-p/YuE2-3B) · [GitHub](https://github.com/multimodal-art-projection/YuE) · [paper](https://arxiv.org/abs/2503.08638)\
**HF id:** `m-a-p/YuE2-3B` · decoder `m-a-p/YuE2-Vae` · cover transcription `m-a-p/SheetSage2`

## Why we care

Another open full-song generator, same job as Music 3 and ACE-Step: lyrics + style → a stereo mix we can ingest, separate, and harvest. YuE2 adds an **editable ABC score** (melody and chords) and a cover path that starts from a transcribed melody. It does not play one-shots from the computer keyboard, and it does not replace `harvest` / `multisample`.

## What it is

One AR–NAR mixture-of-transformers writes a symbolic plan and semantic tokens, then flow-matching acoustic latents. A VAE decodes **48 kHz stereo**. Card lists the checkpoint around 3–4B parameters.

| Mode | Input | Output |
|------|--------|--------|
| Create | style prompt + lyrics, `cot="full"` | Full song plus ABC score artifacts |
| Cover | style + lyrics + melody ABC from SheetSage2, `cot="melody"` | New arrangement anchored to that melody |
| Edit | revised ABC and/or style, same seed | Next version of the same song |

Official quick start: Linux, Python 3.10+, NVIDIA BF16. Authors say use a **24 GB GPU** and **24 GB host RAM**. Their own 4090 table peaks around **11.2 GiB** for one song (about 71 s to make ~3.6 min of audio). This machine is an RTX 5070 **12 GB**, so unquantized might fit with little headroom; that is unverified. Community Q4 GGUF reports are lower VRAM and are not our path until we smoke it.

## License

Inference code, skills, and docs: Apache 2.0. **Weights: CC BY-NC 4.0**, plus a creator note that individual musicians may monetize generated audio, while companies need a separate commercial license for the weights. Fine for personal jamming. Do not vendor the weights into a product.

## Overlap with studio-core

| Their feature | Our equivalent | Verdict |
|---------------|----------------|---------|
| Full-song gen | `studio generate --backend music3` (stub, weights not downloaded) | **Later backend candidate** — isolate like Music 3, do not share the core venv |
| Editable melody/chords | none | **The interesting part** vs Music 3, which has no score |
| Cover from a recording | none local (Music 3 cover is cloud-only) | Needs SheetSage2 in its own env, then YuE2 |
| One note / letter pads / SFZ | `harvest`, `multisample` | **Does not do this** |
| Stem split | `separate --optimal` | Still our job after the WAV lands |

## What to do later

- Smoke one short song only if we want a second full-song backend and the 5070 has free VRAM. Keep it in an isolated env, same rule as Music 3.
- If the score artifacts are good, ingest the WAV and keep the ABC next to the manifest. Do not treat YuE2 as the keyboard.
- Skip until the computer-keyboard pad player exists; that unblocks hearing chops without a MiniLab.

## What not to do

- Don’t download YuE2 instead of building a way to hear harvested one-shots.
- Don’t `uv sync` it into the studio-core venv.
- Don’t expect it to restyle a single drum hit. Cover mode rewrites a whole song from a melody score.
