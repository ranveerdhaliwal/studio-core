# Engine endpoints for MCP / chat layer

These are the studio-core engine API endpoints, available at `http://<host>:8000/api/`.
The optional MCP bridge at `mcp/server.py` wraps them as tools on port 8100.

## Endpoints

| Method | Path | Description | Returns |
|--------|------|-------------|---------|
| GET | `/health` | Engine status | `{ status, version, shared_root }` |
| GET | `/sources` | List all ingested sources | `SourceInfo[]` |
| GET | `/sources/{id}` | Get source details + assets | `SourceInfo` |
| POST | `/ingest` | Upload + normalize audio (multipart) | `{ job_id, source_id }` |
| POST | `/separate` | 4 stems; body `optimal: true` = Demucs + Kim on `other`; or `fine` | `{ job_id }` |
| POST | `/sections` | Structural segmentation | `{ job_id }` |
| POST | `/harvest` | One-shots + tempo-locked loops | `{ job_id }` |
| POST | `/multisample` | Repitch keyboard kit from a chop | `{ job_id }` |
| POST | `/export-ableton` | Drag-ready export folder | `{ job_id }` |
| POST | `/vocals` | Pitch / autotune analysis on a vocal stem | `{ job_id }` |
| GET | `/sources/{id}/vocals` | Read vocal report JSON | `VocalReport` |
| POST | `/identify` | Label each stem layer | `{ job_id }` |
| GET | `/sources/{id}/identify` | Read identify report JSON | `IdentifyReport` |
| POST | `/transcribe` | Audio/stem → MIDI | `{ job_id }` |
| POST | `/analyze` | Tempo + beat detection | `AnalysisResult` |
| POST | `/pattern` | Build MIDI from PatternSpec | `{ path }` |
| POST | `/generate` | ACE-Step (ComfyUI) or Music 3 (`backend: music3`) | `{ job_id }` |
| POST | `/timbre` | RAVE timbre transfer | `{ job_id }` |
| GET | `/jobs/{id}` | Poll job status | `JobRecord` |
| GET | `/jobs` | List all jobs | `JobRecord[]` |

## Long-running jobs

`ingest`, `separate`, `transcribe`, `generate`, `timbre`, `sections`, `harvest`, `multisample`, `export-ableton`, `vocals`, and `identify` return a `job_id` immediately.
Poll `GET /jobs/{job_id}` until status is `completed` or `failed`.

```json
{
  "job_id": "a1b2c3d4e5f6",
  "status": "completed",
  "command": "separate",
  "result": { "source_id": "song_abc12345", "asset_count": 6 },
  "error": null
}
```

## Chat examples

These are the kind of instructions you'd give in a chat with both ableton-mcp and the engine MCP bridge connected:

- "Extract the drums from `/path/to/song.mp3`"
  → calls `ingest` then `separate`
- "Generate a lofi drum loop at 90 BPM"
  → calls `generate` with that prompt
- "Analyze the BPM of source `song_abc12345`"
  → calls `analyze`
- "Build a 4-bar pattern: kick on 1,5,9,13; snare on 5,13; hihat 16th"
  → calls `pattern`
- "Load the new drum stem onto track 3 in Ableton"
  → uses ableton-mcp to insert the file
