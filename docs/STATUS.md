# Where this project is

**Last updated: 2026-11-04.** Current intent is manual remixing and sampled instruments. The user wants a physical MiniLab and is considering bundled Ableton Lite; no Standard purchase or paid sample subscription is needed. Hardware playing remains untested.

Start with [REMIX_WORKFLOW.md](REMIX_WORKFLOW.md). Listen in repo-root [review/](../review/). The agent runs commands and updates those stable MP3 filenames after checking the output.

## What works now

| Area | Verified result |
| --- | --- |
| Download/ingest | User-provided songs downloaded and normalized; original URLs and hashes recorded in the research ledger |
| Stem preparation | Demucs coarse/fine/six-stem and vocal-focused alternatives run on the local RTX 5070 |
| Computer-keyboard playing | Windows LMMS sample playback and keyboard-note recording worked for the user; the earlier Linux setup felt less responsive |
| Manual remixes | Saun Di Jhadi / 2Pac and DtMF / San Francisco have listening mixes and separate editing tracks |
| Repeated mix edits | `studio remix validate/render` reads tracked JSON recipes, caches processed clips, renders versioned WAV/MP3 and aligned tracks, then optionally updates `review/` |
| Timing | Rubber Band finer engine preserves pitch, supports explicit phrase anchors and protected entrances |
| Listening revisions | Stable review filenames; prior versions stay in the song package; A/B choices and subjective feedback recorded |
| Editing handoff | Seven zero-aligned PCM24 tracks for the current DtMF/SF arrangement; importing them at unity recreates the WAV mix |

The user disliked LMMS's interface and plans to mix in Resolve/Fairlight. No native Resolve project or working Resolve MCP import has been verified. Inspect available tools and the running application when that work is requested.

## Current songs

**Free sounds and keyboard test:** 53 anonymously downloaded sounds from nine sources,
plus a 25-note piano-chop kit. User said the notes sound okay on 2026-11-04; physical
keyboard feel awaits connection. See [SAMPLE_LIBRARY.md](SAMPLE_LIBRARY.md) for source
access evidence, restore commands, the browser and mapping steps.

**Tujhe Dekha Toh x 500 Miles:** `engine/recipes/tujhe-dekha-toh-500-miles.json` uses the full piano instrumental and only the isolated Peter, Paul and Mary vocals. First words enter at 0:37, sped up approximately 2.5% overall through sixteen-beat anchors, pitch preserved. Two aligned editing WAVs and the verified preview are ready; see [the source/timing ledger](research/projects/instrumental-dialogue-remix.md). Musical blend awaits user audition.

**DtMF x San Francisco:** `engine/recipes/dtmf-san-francisco.json` is the active editable arrangement. It carries the selected A entrance, fresh Mel-Band Roformer vocal extraction, gentler EQ, faster SF phrasing, quieter intro accents, fuller accompaniment and a longer musical fade before the fixed first words. Changing its shared speed affects vocals and music together. Detailed source, model, mix and verification history is in [the DtMF research card](research/projects/dtmf-two-song-remix.md).

The reusable recipe was migrated against `09_faster_fuller_blend`: DtMF and SF vocal samples matched exactly; music/accent differences were at most one PCM24 step per track, two in the summed mix. Musical changes still require listening; those checks do not certify separation quality.

**Saun Di Jhadi x 2Pac:** the latest beat-aligned MP3 is also in `review/`. Full Saun backing and retained female vocals, with 2Pac starting from source 1:15, are documented in [its research card](research/projects/saun-di-tupac-remix.md). The user confirmed the MP3 voice sounded normal. Historical scripts remain available; this mix has not yet been migrated to a recipe.

**Earlier material:** Southern Nights, Forever/Untouchable and the four initial reference songs remain on disk. Their exports and experiments are not the current review deliverables. Exact source inventories belong to manifests, not a manually maintained track count here.

## What to use next time

From `engine/`, the agent validates the recipe, renders it, inspects `verification.json`, and uses `--publish` to update review. No re-separation is required for ordinary level, placement or fade changes. Unchanged processed clips are cached; new recipe/input content gets a new render directory. Original sources and previous versions are preserved.

Use `recipes/two-song.template.json` for a new pair, after choosing stems and inspecting source boundaries. Existing ingest/analyze/separate/harvest/multisample/export commands still prepare reusable audio and keyboard kits. [USER_GUIDE.md](../USER_GUIDE.md) lists those commands.

Audio is local and ignored by Git. Recipes, code, tests, provenance receipts and docs
are versioned; use Git history for the saved revision. A push does not back up
`engine/studio-shared/` or `review/`. The free-sample restore command uses recorded
hashes/URLs; song assets and unavailable downloads require a separate audio backup.

## Remaining gaps

- Hands-on Resolve import/editing, and any native project/MCP integration.
- A live sample pad or typing-keyboard instrument in the browser panel; Windows LMMS is the tested fallback.
- Automatic pitch correction that writes a new vocal WAV; `studio vocals` is an analysis report.
- Perceptually guaranteed lead/backing/instrument separation. Different models can help, but bleed and artifacts remain song-dependent.

Music 3, YuE2, ACE-Step and RAVE are optional research paths, not prerequisites for this workflow. The generation work was parked; do not download large model sets merely to remix existing songs. Paid hardware and DAWs can wait.

## History and references

[Research index](research/INDEX.md) preserves the original sources and experiments, including Pedro Sampaio's performance workflow and model comparisons. [PLAN.md](../PLAN.md) is the older Ableton/MiniLab-oriented roadmap. Its old tempo guesses and priorities are not current requirements. [AGENTS.md](../AGENTS.md) points agents to the current workflow before the historical command reference.
