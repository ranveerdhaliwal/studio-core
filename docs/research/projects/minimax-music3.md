# MiniMax Music 3 (MiniMax-Music3)

**Status:** `stubbed` (wrapper in; weights not downloaded)  
**Last updated:** 2026-09-04  
**Links:** [Hugging Face](https://huggingface.co/MiniMaxAI/MiniMax-Music3) · [blog](https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model) · [GitHub](https://github.com/MiniMax-AI/MiniMax-Music3) · [API](https://platform.minimax.io/docs/guides/music-generation)  
**HF id:** `MiniMaxAI/MiniMax-Music3` (created 2026-08-07; weights ~63 GB)  
**Related:** [comfyui-minimax-music-production-toolkit.md](comfyui-minimax-music-production-toolkit.md) · [minimax-h3.md](minimax-h3.md) (video, not this model)

**In-repo:** `engine/src/studio_core/music3/README.md` · `generate_music3.py` · `scripts/setup_music3.py`

## Why we care

Same job as ACE-Step: **generate a complete mixed song**, then run our
Deconstruct → Harvest → Play loop. Music 3 is open-weights, claims up to
**5 minutes**, and lists ComfyUI + Diffusers + SGLang-Omni as runtimes.

It does **not** take a note or short clip as input. That job is harvest /
`multisample` / `timbre` (RAVE) / Stable Audio one-shots — see the DAW
sound-design note below. The jplenio ComfyUI toolkit polishes Music 3 *mixes*
(FlashSR, mastering, covers); it does not turn this model into a sampler.

## What it is

Text + lyrics → **one stereo mix** (32 kHz, 16-bit WAV). Not a stem splitter, not a
playable saxophone kit, not a mashup of two existing songs.

| Piece | Size / role |
|-------|-------------|
| Global LLM | 8B, from Qwen3-8B — song structure, first RVQ codebook |
| Local LLM | 0.6B — remaining acoustic codebooks |
| Flow matching | 2.4B — hidden-state synthesis |
| Flow-VAE decoder | 123M → waveform |
| Tokenizer | 8-layer RVQ (semantic 16384 + 7×1024 acoustic) |

**Inputs:** lyrics (section tags `[Verse]` / `[Chorus]` / …) + a music description.
Best results use a Structured Caption: Global Metadata (genre, BPM, key), Vocal Details,
Arrangement.

**Limits (from model card):** CUDA only; no streaming yet; ~5000 text tokens; 9000 acoustic
frames (~6 min at 25 fps, they advertise 5 min songs). Tempo/key/instrumentation are
*generative*, not guaranteed. Open weights have **no reference-audio input**.

## How we use it (studio-core)

| Path | Notes |
|------|--------|
| **Local Diffusers** (default here) | Isolated `engine/.venv-music3`. Full bf16 claimed on **24 GB+**; leaf offload claimed **8 GB** (slow). This machine: RTX 5070 **12 GB** → offload. |
| **SGLang-Omni** | `MUSIC3_BASE_URL` → `/v1/audio/speech`. Official serve path wants **two CUDA GPUs** — skip on this box. |
| **ComfyUI** | Listed upstream; no blueprint in our sibling install. |
| **Cloud API** | `music-3.0` / `music-cover` — not the default (local-first). |

```bash
cd engine
python scripts/setup_music3.py              # venv only
python scripts/setup_music3.py --download   # ~63 GB when ready
uv run studio generate "Genre: …" --backend music3 --lyrics-file lyrics.txt --duration 30 --ingest
```

Download: `hf download MiniMaxAI/MiniMax-Music3 --local-dir studio-shared/models/MiniMax-Music3`.

## License

MiniMax-Music3 **Community License**: use/modify/distribute OK; commercial OK under
**$20M/year** with “MiniMax-Music3” shown in the UI; above that need written auth.
AUP forbids IP-infringing / harmful use. Fine-tuned from Qwen3-8B (Apache 2.0); DiT from
Stable Audio tools (MIT).

## Overlap with studio-core

| Their feature | Our equivalent | Verdict |
|---------------|----------------|---------|
| Full-song gen | `studio generate --backend music3` | **Adopted (stub)** — wrapper in; first GPU smoke after download |
| Structured BPM/key in prompt | `studio analyze` on the *output* | Use analyze after ingest; don’t trust prompt BPM blindly |
| Cloud music API / cover | none (local-first) | **Skip** as default |
| Instrument / sax tones | free SFZ + harvested stems | **Does not replace** — mixed song ≠ keyboard kit |
| Stem split | `separate --optimal` | **Skip** — we already do Demucs + Kim |
| Sample an existing song | `fetch` / `ingest` | **Do not feed Music 3** — it cannot take a reference WAV |

**Fit:** generate WAV → `studio ingest` (`--ingest`) → `--optimal` separate → harvest →
MiniLab / Ableton.

## DAW sound-design goal (2026-09-04)

The user wants LLMs/models to **invent a sound they cannot find**, or **take a
note/clip and change it**, then drop WAV/SFZ into Ableton.

| Need | Music 3 open weights | Better path in this repo |
|------|----------------------|--------------------------|
| Unique one-shot / tone | Only as a side-effect of a full mix | Stable Audio (ComfyUI) → `multisample`; or harvest a generated song |
| Morph this clip | **No** audio-in | `timbre` (RAVE models); ACE-Step cover later; Ableton Simpler |
| Restyle a whole song | Cloud `music-cover` only (not local) | Harvest + Ableton, or ACE-Step cover sidecar |
| Finished 3–5 min song | **Yes** — this is the model | `studio generate --backend music3` then our pipeline |

## What not to do

- Don’t vendor the 63 GB stack into `engine/` or share the studio-core venv.
- Don’t use it as the sax/keyboard instrument path.
- Don’t call the MiniMax cloud API unless we explicitly add an optional extra.
- Don’t expect remixes of two real tracks; that’s Ableton + harvested stems.

## What to do later

- [x] Thin `studio generate --backend music3` (HTTP + isolated Diffusers runner)
- [ ] Smoke **one short (~30s) local Diffusers gen** on the 5070 with offload after weights download
- [ ] Prompt rewriter skill (`music-caption-rewriter`) is optional
- [ ] ComfyUI Music 3 template only if Diffusers path is painful

## Assumptions

- Card VRAM claims (8 GB offload) are unverified on this GPU.
- SGLang two-GPU requirement makes HTTP sidecar a non-default on this machine.
- Output is a **mix**; backing vox / guitar still need our separator.
