"""Optional MCP server wrapping the studio-core engine API.

Exposes engine endpoints as MCP tools so a single chat can both
control Ableton (via ableton-mcp) and trigger engine jobs.

Usage:
    python -m daw.mcp.server
    # or: uvicorn daw.mcp.server:app --port 8100
"""

from __future__ import annotations

import httpx
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="studio-core MCP bridge")

ENGINE_BASE = "http://localhost:8000/api"


class ToolResult(BaseModel):
    content: str
    is_error: bool = False


def _engine(method: str, path: str, **kwargs) -> dict:
    """Call the engine API."""
    with httpx.Client(base_url=ENGINE_BASE, timeout=30.0) as client:
        resp = getattr(client, method)(path, **kwargs)
        resp.raise_for_status()
        return resp.json()


# ---- MCP tool-style endpoints ----

@app.get("/health")
def health() -> dict:
    return _engine("get", "/health")


@app.post("/tools/ingest")
def tool_ingest(file_path: str, force: bool = False) -> ToolResult:
    """Ingest a local audio/video file."""
    try:
        import json
        with httpx.Client(base_url=ENGINE_BASE, timeout=300) as client:
            with open(file_path, "rb") as f:
                resp = client.post(
                    f"/ingest?force={force}",
                    files={"file": (file_path.split("/")[-1], f)},
                )
                resp.raise_for_status()
        return ToolResult(content=json.dumps(resp.json()))
    except Exception as exc:
        return ToolResult(content=str(exc), is_error=True)


@app.post("/tools/separate")
def tool_separate(source_id: str, force: bool = False) -> ToolResult:
    try:
        import json
        result = _engine("post", "/separate", json={"source_id": source_id, "force": force})
        return ToolResult(content=json.dumps(result))
    except Exception as exc:
        return ToolResult(content=str(exc), is_error=True)


@app.post("/tools/transcribe")
def tool_transcribe(source_id: str, stem: str | None = None) -> ToolResult:
    try:
        import json
        result = _engine("post", "/transcribe", json={"source_id": source_id, "stem": stem})
        return ToolResult(content=json.dumps(result))
    except Exception as exc:
        return ToolResult(content=str(exc), is_error=True)


@app.post("/tools/analyze")
def tool_analyze(source_id: str, stem: str | None = None) -> ToolResult:
    try:
        import json
        params = f"?source_id={source_id}"
        if stem:
            params += f"&stem={stem}"
        result = _engine("post", f"/analyze{params}")
        return ToolResult(content=json.dumps(result))
    except Exception as exc:
        return ToolResult(content=str(exc), is_error=True)


@app.post("/tools/generate")
def tool_generate(prompt: str, duration: float = 8.0) -> ToolResult:
    try:
        import json
        result = _engine("post", "/generate", json={"prompt": prompt, "duration": duration})
        return ToolResult(content=json.dumps(result))
    except Exception as exc:
        return ToolResult(content=str(exc), is_error=True)


@app.post("/tools/timbre")
def tool_timbre(input_path: str, model_name: str) -> ToolResult:
    try:
        import json
        result = _engine("post", "/timbre", json={"input_path": input_path, "model_name": model_name})
        return ToolResult(content=json.dumps(result))
    except Exception as exc:
        return ToolResult(content=str(exc), is_error=True)


@app.post("/tools/pattern")
def tool_pattern(bpm: float = 120, bars: int = 2, kick: str = "", snare: str = "", hihat: str = "") -> ToolResult:
    """Build a MIDI pattern from simple params (for chat use)."""
    try:
        import json
        tracks = []
        if kick:
            tracks.append({"instrument": "kick", "steps": [int(x) for x in kick.split(",")]})
        if snare:
            tracks.append({"instrument": "snare", "steps": [int(x) for x in snare.split(",")]})
        if hihat:
            if any(c.isalpha() for c in hihat):
                tracks.append({"instrument": "hihat", "subdivision": hihat})
            else:
                tracks.append({"instrument": "hihat", "steps": [int(x) for x in hihat.split(",")]})
        result = _engine("post", "/pattern", json={
            "bpm": bpm, "bars": bars, "beats_per_bar": 4, "steps_per_beat": 4, "tracks": tracks,
        })
        return ToolResult(content=json.dumps(result))
    except Exception as exc:
        return ToolResult(content=str(exc), is_error=True)


@app.get("/tools/job")
def tool_job_status(job_id: str) -> ToolResult:
    try:
        import json
        result = _engine("get", f"/jobs/{job_id}")
        return ToolResult(content=json.dumps(result))
    except Exception as exc:
        return ToolResult(content=str(exc), is_error=True)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8100)
