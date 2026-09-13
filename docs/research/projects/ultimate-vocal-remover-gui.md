# Ultimate Vocal Remover GUI (UVR)

**Status:** `reviewed`  
**Links:** [GitHub](https://github.com/Anjok07/ultimatevocalremovergui) · [site](https://ultimatevocalremover.com/) · [v5.6 release](https://github.com/Anjok07/ultimatevocalremovergui/releases/tag/v5.6)  
**License:** MIT (models require attribution per README)

## Why we care

UVR is the dominant open-source vocal/stem separation desktop app (~26k stars). It trains and ships
many of the models the community still recommends (MDX-Net, VR karaoke, Demucs integration,
BS-Roformer / Kim variants). **studio-core does not fork UVR** — we wrap
[python-audio-separator](https://github.com/nomadkaraoke/python-audio-separator), which exposes the
same model families headlessly. UVR is the best reference for *which* models and *which multi-pass /
ensemble workflows* are worth automating in our CLI.

## What it is

| Layer | Role |
|-------|------|
| `UVR.py` | Monolithic Tkinter GUI (~400 KB) |
| `separate.py` | Orchestration: VR, MDX, Demucs, ONNX, ensemble |
| `lib_v5/` | MDX-Net (`mdxnet.py`, `tfc_tdf_v3.py`), STFT chunking (`spec_utils.py`), VR network |
| `demucs/` | Vendored Demucs runner |
| `models/` | Downloaded weights (not in repo) |

Model families:

- **VR** — older spectrogram U-Nets; karaoke / de-reverb specialists; lower SDR than modern stacks
- **MDX-Net / MDX23C** — strong 2-stem vocal/instrumental; community ensemble staple
- **Demucs v3/v4** — 4-stem; `htdemucs_ft` is our coarse pass today
- **Roformer** (BS-Roformer, MelBand, Kim Duality v2) — current SOTA for vocals per community + MVSEP benches

Key UX concepts:

- **Ensemble mode** — run N models in parallel, blend with Average / Max Spec / Min Spec (quality ↑, time ↑)
- **Sequential chains** — not built-in; users manually feed pass-1 output into pass-2 (e.g. Demucs → Kim on `other`)
- **Chunk / window / shift** — `spec_utils.py` overlap-add STFT inference; lower segment size fixes OOM
- **Post-tools** — Rubber Band pitch/time stretch, matchering loudness match (not separation)

## Overlap with studio-core

| UVR feature | Our equivalent | Verdict |
|-------------|----------------|---------|
| Demucs 4-stem | `studio separate` → `htdemucs_ft.yaml` | **Have it** |
| Kim on mixed stem | `separate --optimal` → Kim on `other` → `backing_vocals` | **Have it** (automated sequential chain) |
| 6-stem Demucs | `separate --fine --fine-mode 6stem` | **Have it** |
| Roformer 4-stem | `ROFORMER_4STEM` constant, not default | **A/B later** |
| Ensemble (multi-model blend) | none | **Interesting** — 2–4× GPU; try on one ref track |
| VR karaoke / de-reverb models | none | **Defer** — niche; add via audio-separator if needed |
| GUI + model download center | `panel/` optional; models on first `separate` | **Skip UI fork** |
| Pitch/time stretch | none | **Maybe later** for export / half-time BPM fixes |
| `lib_v5` inference code | `audio-separator` wrapper | **Do not vendor** — wrap don't reimplement |

## What to do later

1. **A/B Roformer coarse pass** on Saun Di / Chandigarh vs `htdemucs_ft` (VRAM + quality).
2. **Optional `--ensemble vocals`** — run 2 models (e.g. Kim + MDX23C vocal), average stems; measure time on RTX 5070.
3. **Document segment/OOM knobs** if audio-separator exposes them for long DJ mixes (9:45 Desi Mix).
4. **Do not** install UVR as a dependency or copy `lib_v5/` — stay on audio-separator + pinned onnx.

## How to verify (if we experiment)

```bash
cd engine
uv run studio separate <ID> --optimal --force   # current baseline
# Future: try ROFORMER_4STEM or ensemble flag once implemented
```

## Last updated

2026-08-21
