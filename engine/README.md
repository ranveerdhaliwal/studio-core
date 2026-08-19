# studio-core engine

Python 3.11+ engine managed with [uv](https://docs.astral.sh/uv/).

## Setup

```bash
# Install uv if needed: https://docs.astral.sh/uv/getting-started/installation/
# On Linux/WSL, ML deps need a C compiler: sudo apt install build-essential
cp .env.example .env
uv sync --extra ml --extra dev    # stems, transcribe, tests
uv run studio doctor
```

`numpy<2` and `onnx<1.19` stay pinned so TensorFlow/basic-pitch and Kim Vocal 2 keep working. Do not `uv sync` MiniMax Music 3 into this venv.

## Optional: MiniMax Music 3

Isolated env + optional weight download (not committed; ~63 GB):

```bash
python scripts/setup_music3.py              # create .venv-music3
python scripts/setup_music3.py --download   # when you are ready to generate

uv run studio generate "Genre: … BPM: …" \
  --backend music3 --lyrics-file lyrics.txt --duration 30 --ingest
```

Details: [src/studio_core/music3/README.md](src/studio_core/music3/README.md).

## CLI

```bash
uv run studio doctor    # Phase 0 readiness
```
