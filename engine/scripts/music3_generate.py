#!/usr/bin/env python3
"""Isolated MiniMax Music 3 runner — Diffusers ModularPipeline.

Runs inside engine/.venv-music3 (not the studio-core venv). Job JSON:

  prompt, lyrics, audio_duration, seed, model_path, output, offload

Code matches the Hugging Face model card (commit dafe373 / PR #14456).
Does not download weights; model_path must already exist.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: music3_generate.py <job.json>", file=sys.stderr)
        return 2
    job = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    model_path = Path(job["model_path"])
    output = Path(job["output"])
    if not model_path.is_dir():
        print(f"weights not found: {model_path}", file=sys.stderr)
        return 1

    import soundfile as sf
    import torch
    from diffusers import ModularPipeline

    offload = bool(job.get("offload", True))
    if offload:
        from diffusers import ComponentsManager
        from diffusers.hooks import apply_group_offloading

        manager = ComponentsManager()
        manager.enable_auto_cpu_offload(device="cuda")
        pipe = ModularPipeline.from_pretrained(str(model_path), components_manager=manager)
        pipe.load_components(dtype=torch.bfloat16)
        apply_group_offloading(
            pipe.language_model,
            onload_device=torch.device("cuda"),
            offload_type="leaf_level",
            use_stream=True,
        )
    else:
        pipe = ModularPipeline.from_pretrained(str(model_path))
        pipe.load_components(dtype=torch.bfloat16)
        pipe.to("cuda")

    kwargs: dict = {
        "prompt": job["prompt"],
        "lyrics": job["lyrics"],
        "audio_duration": float(job["audio_duration"]),
        "output": "audios",
    }
    seed = job.get("seed")
    if seed is not None:
        kwargs["generator"] = torch.Generator("cuda").manual_seed(int(seed))

    audio = pipe(**kwargs)[0]
    output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output), audio.T.float().cpu().numpy(), pipe.sampling_rate)
    print(f"wrote {output}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
