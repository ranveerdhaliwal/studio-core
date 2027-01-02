# Panel checks

The React panel lives at the engine root after a build. Sample Desk at `/api/extractor` is a separate UI. The panel adapts the boundary validation and error recovery patterns from Code Foundations 0.1.0. It builds independently.

## Verify the panel

Use Node 22.22 or later. From `panel/` run the following.

```sh
npm ci
npm test
npm run build
npx playwright install chromium  # only if this browser revision is absent
npm run test:browser
```

The browser suite serves the production build on loopback with the Vite development proxy disabled. It intercepts API calls, rejects unexpected endpoints and closes the browser and server after testing. Rebuild after source edits. Never point these tests at a personal library, generation server or paid service.

- Keep the multipart boundary browser-owned. A rejected upload must allow a fresh selection of the same file. An incomplete receipt must never start polling. A completed job must match its receipt, command and source or output. Stop tracking must also work during a status retry.
- Check both a refused source list and a refused source detail. Keep separation disabled until the correct source has loaded. Recover by retrying the read. A failed refresh keeps previous source rows visible and disabled. Inactive tabs pause library reads while accepted jobs keep polling. Sample Desk opens in a separate tab to preserve drafts.
- A failed status request is different from a failed job. **Check again** reads the original job without another POST. **Stop tracking** leaves the worker running. Confirm active jobs retain their source when switching tabs and sources. Reloading the whole page clears browser tracking.
- Use stable `data-testid` values for component roots, controls and state changes. Scope shared selectors to their view and use accessible names for tabs. Exercise keyboard focus, long IDs, 200% text and 320, 390, 639, 640, 768, 1023, 1024 and 1360 CSS pixel widths. Expected gutters inside the centered shell are 16, 24 and 32 px. Controls target at least 44 px.
- The pattern request test inspects JSON. The browser suite never renders a real track.

## Verify the engine

From `engine/`, use the existing development environment with FFmpeg and ffprobe on PATH. For the path checks use the sibling ComfyUI installation or set `COMFYUI_ROOT` to the existing directory containing main.py and the ACE-Step blueprint. No running ComfyUI service is necessary.

```sh
.venv/bin/pytest -q
.venv/bin/ruff check src tests
```

The upload tests use silent WAVs and temporary shared roots. Verify an identical retry, a forced normalization and a different recording under the same filename. The original bytes must survive. The upload handler stages files on the sources filesystem, decodes one audio frame and uses hard links to publish without replacing existing files. Use storage with hard-link support. An invalid name or undecodable first frame must leave neither a source nor a job. A later conversion failure keeps the original available for retry. Test concurrent uploads, long names, missing or empty normalized WAVs and forced conversion failures. An interrupted conversion must leave the previous WAV and manifest intact.

Worker checks in `engine/tests/test_panel_workers.py` use mocked HTTP, rendering and subprocess calls. Cover partial, failed and empty ComfyUI results plus naming conflicts. Select Timbre checkpoints by name from `instruments/` through the API. Explicit external checkpoint paths remain a CLI option. Use only trusted checkpoints. The local API can read files by path and belongs on loopback.

Pattern requests validate MIDI timing, tracks and grid size before writing. The API limits a pattern to 256 tracks, 65,536 grid steps and 65,536 events. Default output names include a unique suffix. Explicitly named CLI outputs retain their existing behavior.

For an end-to-end browser check, start a fresh engine on an unused loopback port with a temporary `STUDIO_SHARED_ROOT` set **before** app creation. Restrict writes to `/api/ingest`. Upload an unreadable fixture, a silent WAV, that same WAV again and a second length under the same name. Reload and confirm two sources, both normalized outputs and no browser errors. Stop only the disposable server.

Record tested revisions and any integration limits in the local research ledger.
