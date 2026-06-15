# studio-core engine

Python 3.11+ engine managed with [uv](https://docs.astral.sh/uv/).

## Setup

```bash
# Install uv if needed: https://docs.astral.sh/uv/getting-started/installation/
# On Linux/WSL, ML deps need a C compiler: sudo apt install build-essential
cp .env.example .env
uv sync
uv sync --extra ml    # audio-separator, basic-pitch (Phase 1+)
uv run studio doctor
```

## CLI

```bash
uv run studio doctor    # Phase 0 readiness
```
