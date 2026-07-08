"""Make PyTorch-bundled CUDA libs visible to onnxruntime-gpu on WSL/Linux.

WSL often has `nvidia-smi` + PyTorch CUDA working, but no system `libcudart`
on the default linker path. onnxruntime-gpu then fails to import. Torch ships
`nvidia/cu13/lib/libcudart.so.13` in the venv — prepend it before ML imports.
"""

from __future__ import annotations

import os
from pathlib import Path


def ensure_cuda_lib_path() -> str | None:
    """Prepend torch's bundled CUDA lib dir to LD_LIBRARY_PATH if present.

    Call before importing onnxruntime or audio_separator. Returns the path
    added, or None if nothing was done.
    """
    candidates: list[Path] = []
    try:
        import torch

        site = Path(torch.__file__).resolve().parent.parent  # .../site-packages
        candidates.append(site / "nvidia" / "cu13" / "lib")
    except ImportError:
        pass

    cu_lib = next((p for p in candidates if (p / "libcudart.so.13").is_file()), None)
    if cu_lib is None:
        return None

    path = str(cu_lib)
    existing = os.environ.get("LD_LIBRARY_PATH", "")
    parts = [p for p in existing.split(":") if p]
    if path in parts:
        return path
    os.environ["LD_LIBRARY_PATH"] = f"{path}:{existing}" if existing else path
    return path
