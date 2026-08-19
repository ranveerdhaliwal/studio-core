#!/usr/bin/env python3
"""Create an isolated Music 3 venv. Does not download the ~63 GB weights.

    cd engine
    python scripts/setup_music3.py
    python scripts/setup_music3.py --download   # optional; long + ~63 GB

Weights stay out of the studio-core lockfile / .venv (TensorFlow + onnx pins).
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]
VENV = ENGINE / ".venv-music3"
DIFFUSERS_PIN = "git+https://github.com/huggingface/diffusers@dafe3733fcfdbf3c48915fe77be3aef65b5d6a2d"
LOCAL_DIR = ENGINE / "studio-shared" / "models" / "MiniMax-Music3"


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(ENGINE), check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download",
        action="store_true",
        help="hf download MiniMaxAI/MiniMax-Music3 into studio-shared/models/ (~63 GB)",
    )
    parser.add_argument("--force", action="store_true", help="recreate the venv")
    args = parser.parse_args()

    uv = shutil.which("uv")
    if not uv:
        print("uv not on PATH", file=sys.stderr)
        return 1

    if args.force and VENV.exists():
        shutil.rmtree(VENV)

    if not VENV.exists():
        run([uv, "venv", str(VENV), "--python", "3.11"])

    python = VENV / "bin" / "python"
    run(
        [
            uv,
            "pip",
            "install",
            "--python",
            str(python),
            DIFFUSERS_PIN,
            "transformers",
            "accelerate",
            "soundfile",
            "huggingface_hub",
        ]
    )

    if args.download:
        LOCAL_DIR.mkdir(parents=True, exist_ok=True)
        run(
            [
                str(python),
                "-c",
                (
                    "from huggingface_hub import snapshot_download; "
                    "snapshot_download('MiniMaxAI/MiniMax-Music3', "
                    f"local_dir=r'{LOCAL_DIR}')"
                ),
            ]
        )
        print(f"weights → {LOCAL_DIR}")
    else:
        print(f"venv ready: {python}")
        print("Download weights when you want to generate (~63 GB):")
        print("  python scripts/setup_music3.py --download")
        print(f"  # → {LOCAL_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
