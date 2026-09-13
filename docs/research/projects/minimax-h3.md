# MiniMax H3

**Status:** `reviewed; installed locally; not run during this audit`  
**Links:** [official GitHub](https://github.com/MiniMax-AI/MiniMax-H3) · [official model card](https://huggingface.co/MiniMaxAI/MiniMax-H3) · [official overview](https://www.minimax.io/blog/minimax-h3)  
**License:** MiniMax H3 Community License Agreement; review its use restrictions before distribution

## What it is

MiniMax H3 is an omni-modal **audio-video generation model**, not a music generator. It accepts text
and, depending on the checkpoint, first/last frames or reference images, video, and audio. It emits
4–15 second video at 24 FPS with native 32 kHz stereo sound. The two main task families are:

- **FL2VA:** text-to-audio-video and first/last-frame-to-audio-video
- **Ref2VA:** reference-to-audio-video using images, videos, and/or standalone audio

This is separate from **MiniMax Music 3**, which generates full songs from a prompt and lyrics.

## What is installed here

The ComfyUI installation contains a substantial H3 stack:

- three roughly 21 GB int8 transformer variants: FL2VA, Ref2VA, and a hybrid checkpoint;
- a roughly 15.7 GB Qwen3-VL 32B text encoder plus a smaller 5.2 GB 4B option;
- a roughly 5.2 GB video VAE and 605 MB audio VAE;
- FL2VA and Ref2VA four-step Turbo LoRAs at roughly 2 GB each;
- `ComfyUI-MiniMaxH3-Easy`, which exposes text, image, keyframe, reference-video, and audio inputs;
- `ComfyUI-MiniMaxH3-Contex-Loop`, which chains reviewed shots while carrying visual motion and
  optional audio context forward.

The local WanGP profile records a verified conservative path for the RTX 5070 12 GB: 768×1344,
107 frames (about 4.46 seconds), 20 steps, about 18 minutes wall time, roughly 9.1 GB peak VRAM,
and roughly 20 GB of model state pinned in system RAM. It also records native dialogue as unreliable
in that configuration and recommends treating ambient audio as the safer output.

Existing setup artifacts under ComfyUI show that the installation has previously produced small H3
test clips and chain manifests. No checkpoint was imported and no inference was run during this audit.

## Where it fits

H3 belongs **after** studio-core's audio workflow:

```text
Reference/song idea → studio-core → Ableton/final audio → H3 shot generation → video editor
```

Best uses:

1. Generate 4–15 second music-video shots from cover art, a first/last frame, or character references.
2. Feed an approved song excerpt as a timing or sound reference in Ref2VA.
3. Use Contex Loop for longer sequences assembled from separately reviewed clips.
4. Generate visualizers, social teasers, lyric/subtitle shots, transitions, and B-roll.

Poor uses:

- stem separation, loop harvesting, transcription, or multisampling;
- replacing Music 3 as a song generator;
- producing the final mastered soundtrack—the generated 32 kHz audio should not replace the Ableton
  master;
- running concurrently with other large local models on the 12 GB GPU.

## Recommended integration later

Keep H3 in the video application and add only a small handoff from studio-core:

1. Export the mastered song or a selected 4–15 second excerpt plus BPM, key, title, and section label.
2. Create a video-shot brief containing duration, aspect ratio, references, and the exact audio excerpt.
3. Submit that brief to a saved ComfyUI workflow only when the GPU is free.
4. Return the generated MP4 path to the project manifest as a related video asset.
5. Preserve the original mastered audio and let the video editor decide whether to mute or mix H3's
   native soundtrack.

Do not add H3 weights or inference dependencies to the studio-core Python environment. A file/API
handoff keeps GPU scheduling, failures, and the large video dependency tree isolated.

## First future experiment

When GPU memory is available, use one finished 5-second hook and one still image. Compare:

- FL2VA with the still as the first frame;
- Ref2VA with the still plus the exact hook audio;
- native H3 audio muted versus retained only for ambience.

Judge visual continuity, beat alignment, subject consistency, render time, peak VRAM, and whether the
original song remains easy to re-sync. Do not start with Contex Loop until a single-shot workflow is
repeatable.

## Last updated

2026-08-22
