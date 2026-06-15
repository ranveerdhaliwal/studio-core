# Fixtures

Real captured outputs from external tools. Code must be written against these, not invented shapes.

## Phase 0 — ACE-Step (required before Phase 4)

1. Build a minimal ACE-Step text→music workflow in ComfyUI.
2. **Save (API Format)** → `acestep_workflow.api.json`
3. Save one real `/prompt` → `/history` → `/view` round-trip (request + response JSON).

Do not implement `generate.py` until these files exist.
