# Fixtures

Real captured outputs from external tools. Code must be written against these, not invented shapes.

**Last updated:** 2026-08-14

## ACE-Step / ComfyUI (required before `studio generate`)

**ComfyUI install** (sibling of music-app — separate `.venv`, shared with video-app):

```
/home/ranveer/app/ComfyUI-setup/ComfyUI
```

| Setting | Value |
|---------|-------|
| API | `http://localhost:8188` (`COMFYUI_BASE_URL` in `engine/.env`) |
| Root override | `COMFYUI_ROOT` (optional; auto-detects sibling) |
| Blueprint | `blueprints/Text to Audio (ACE-Step 1.5).json` |

studio-core only **HTTP-calls** ComfyUI. Exporting the API fixture writes **only** into
`music-app/engine/fixtures/` — it does not modify ComfyUI blueprints or video-app.

### Capture API fixture (agent or human)

When ComfyUI is allowed to run:

1. Start ComfyUI from `/home/ranveer/app/ComfyUI-setup/ComfyUI` (its own `.venv`), port 8188.
2. Load blueprint **Text to Audio (ACE-Step 1.5)** — do **not** Save over the blueprint file.
3. **Save (API Format)** → `engine/fixtures/acestep_workflow.api.json`
4. Optional: one `/prompt` → `/history` → `/view` round-trip JSON for tests.

`studio doctor` reports ComfyUI reachability and whether the fixture exists.
`comfyui_paths.resolve_comfyui_root()` / `ace_step_blueprint_path()` locate the install.

Do not invent node IDs — capture the real API workflow first.

## MiniMax Music 3 (`studio generate --backend music3`)

Not a ComfyUI fixture. Isolated venv + weights — see `engine/src/studio_core/music3/README.md`.
Do not install Music 3 into the studio-core `.venv`.
