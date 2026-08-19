"""Model choices for multi-pass stem separation.

Uses python-audio-separator (Demucs, MDX-Net, Roformer). Each pass picks the
best model for that job — no presets UI, just fixed optimal assignments.
"""

from __future__ import annotations

# Pass 1 — full-mix 4-stem (fast, industry standard on GPU).
COARSE_4STEM = "htdemucs_ft.yaml"

# Pass 2 — 2-way vocal/instrumental on a mixed stem (backing hook vox in ``other``).
VOCAL_2WAY = "Kim_Vocal_2.onnx"

# Optional full-mix 6-stem (guitar + piano) when requested via --fine-mode 6stem.
FULL_6STEM = "htdemucs_6s.yaml"

# Roformer 4-stem alternative (heavier VRAM; reserved for future A/B).
ROFORMER_4STEM = "model_bs_roformer_ep_368_sdr_12.9628.ckpt"
