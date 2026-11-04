# Manual remix workflow

Updated 2026-10-16. The user chooses and arranges real song material. The agent runs commands; buying a DAW or MIDI keyboard is not a prerequisite. Use this guide for a new song or an iteration on an existing mix.

## One place to listen, one place to edit

- `review/` at the repo root contains the latest listening MP3 per remix, using stable song names. Put temporary A/B candidates here only when requested; preserve them in the remix package after a choice.
- `engine/recipes/` contains tracked JSON arrangements. Change a recipe instead of writing another song-specific Python script.
- `engine/studio-shared/remixes/<name>/renders/<fingerprint>/` contains the rendered WAV, MP3, aligned tracks, recipe snapshot, actual placements, source hashes and verification. Old revisions remain available.
- Original audio, full stems and prepared backing tracks stay immutable. The current recipe's prepared DtMF tracks and approved first syllable live in `recipe-inputs/`. They are independent of the historical Python builders. The current recipe requires these local files and the registered source stems; Git alone does not contain copyrighted audio.

## Current mix: common requests

Edit `engine/recipes/dtmf-san-francisco.json`. Run from `engine/`:

```bash
uv run studio remix validate recipes/dtmf-san-francisco.json
uv run studio remix render recipes/dtmf-san-francisco.json
# After inspecting verification.json and, when needed, comparing the audio:
uv run studio remix render recipes/dtmf-san-francisco.json --publish
```

`--publish` updates the stable MP3 in repo-root `review/` only after checks pass. This is a local file update, not an internet release. An unchanged recipe and unchanged inputs reuse the verified render. Changes produce a new revision automatically. `--force` rebuilds the same revision and its processed clips; it does not delete other revisions or arbitrary files.

| Request | Recipe control |
| --- | --- |
| Quieter intro accents | Lower `gain_db` on `07_San_Francisco_intro_highlights` |
| Louder San Francisco background | Raise `gain_db` on `06_San_Francisco_music` |
| Louder Scott voice | Raise `gain_db` on `05_San_Francisco_natural_vocals` |
| Both SF vocals and music faster | Increase shared `speeds.san_francisco`; both tracks use it |
| 4% faster than the current setting | Multiply its speed value by `1.04`; do not add four percentage points blindly |
| Longer musical fade, same first words | Extend first music clip's `preroll.seconds`, select an earlier `preroll.source_start`, and lengthen `fade_in`; leave vocal `at` fixed |
| Keep the exact opening syllable | Keep `preserve_entry_seconds` and `entry_reference`; later words accelerate after that protected interval |
| Move a phrase | Change `at` in matching vocal/music clips; music preroll is relative to that entrance |
| Different hook/line | Change source anchors and project placement after checking the original audio; timestamps are evidence, not a lyric detector |
| Add a sampled accent | Add a short clip on the highlights track; optional `reverse`, fades, gain, and a second quieter delayed clip for echo |
| Try different vocal isolation | Point the vocal clips at the new registered WAV, compare at similar loudness, and rebuild from that source |

The current anchors already include the earlier 3% timing change. The shared `1.04` control adds another 4% after the protected entry. It is not an absolute BPM. Musical beat markers and phrase starts remain explicit; increasing speed does not automatically move the hook or close the space after a phrase.

Current first vocal clip starts at **17.319025s**. Its first **0.40s** of delivered audio is preserved, followed by a **0.05s** crossfade into the newly stretched source. The first music fade starts **1.8s earlier**, lasting **2.4s**. `entry_reference` copies already processed audio: it is useful for small edits to this take, not something to reuse for an unrelated song or a new vocal extraction.

## Start another song

1. Record the exact supplied URL, date, intended use, verification state, local results and next action in `docs/research/projects/`; link its card in `docs/research/INDEX.md`. Confirm source identity from metadata. Keep hashes/model identities for tested results.
2. Reuse existing downloads and manifests. Otherwise use `studio fetch` or `ingest`; ordinary remix work does not require a generation model.
3. Choose separation for the material. Coarse drums/bass/music can be enough. The Kim pass on `other` finds residual backing vocals; it is not a guaranteed main-vocal extractor. Six-stem guitar/piano estimates can contain bleed or be nearly empty. For San Francisco we tried a full-song Mel-Band Roformer vocal/accompaniment split and lighter EQ after the user disliked the earlier vocal. That is a tested candidate, not a universal best model or proof of restored quality.
4. Identify useful source starts/ends, vocal pickups, held last words, beat/drop times and the precise hook repeat. Check recurring beats on the drum stem. Do not infer one song's tempo from another song's analyzer result. Whole-track BPM/key estimates can be wrong or ambiguous.
5. Copy `engine/recipes/two-song.template.json`, choose a new `name` and `review_name`, and replace the placeholder source files, durations and anchors. Paths are relative to `base_dir`, which itself is relative to the recipe file; execution CWD does not change them. Use normalized mono/stereo WAV at the recipe sample rate (44.1 or 48kHz). Mono is duplicated into stereo; unexpected rates/channels fail with an actionable error.
6. Set the main arrangement first: opening, first beat, first vocal, return hook, overlap and ending. Then refine vocal clarity, phrase timing, gains, fades, and finally decorative accents. Keep every source's corresponding vocal/music maps consistent.
7. Render, inspect verification, publish locally and ask for listening feedback on the changed passage. Save meaningful choices and unresolved quality concerns in the song's ledger. The agent runs these steps; the user need not enter terminal commands.

## Recipe semantics

A track has `name`, `gain_db`, and additive `clips`. Each clip names an input WAV and an `at` timeline position. `anchors` are pairs of **absolute source seconds, relative output seconds**. Both axes must increase; the first output time is zero. Example: `[[20,0],[28,8],[38,16]]` maps source 20–38s into 16s, aligning source 28s at output 8s.

A shared `speed` control divides target intervals after `preserve_entry_seconds`. Rubber Band's offline finer engine preserves pitch; the source is rendered directly each time, rather than time-stretching an MP3 or a previously stretched mix. Identity maps bypass stretching. Do not change sample rate to speed up a voice.

`preroll` inserts a source segment before the mapped entrance, while retaining that entrance's timeline position. Choose its source start to preserve musical continuity. Fade duration is measured from the beginning of the resulting clip, including preroll. Vocal and instrumental entrances can therefore differ. A continuous pickup and main section should use one clip/map and one fade, not two adjacent fades that create a dip.

Processing order: source crop → optional reverse → timing map → FFmpeg filters → optional RMS normalization → clip linear gain → half-sine fades → optional approved-entry splice → timeline placement → track dB gain. `normalize_rms` is intended for quiet short accents, not automatic mastering. FFmpeg filter strings must preserve frame count and stereo channels.

Keep full precision for measured times. Validation rejects unknown fields (including misspelled gain fields), invalid anchors, nonfinite values, mismatched sample rates, missing inputs, out-of-bounds source/timeline edits and overlapping fades. An input-content change creates a new render/cache identity even if the filename is unchanged. Clip caching excludes placement and track gain, so small balance and placement edits avoid another stretch pass. `ENGINE_VERSION` must be bumped if processing semantics change.

## What we learned by listening

- Fade duration and clip placement solve different problems. A long fade starting at the beat can hide the first syllable; start the musical fade earlier while pinning the words.
- Speed and pitch are separate. Use pitch-preserving timing, retain source WAVs, and compare the DAW to the exported preview when a voice sounds deeper. The earlier LMMS live-playback report did not establish that the exported MP3 was detuned; the user said that preview sounded normal.
- Isolation, stretching, EQ/compression, competing instruments, source quality and MP3 encoding can all affect the impression of clarity. A brighter spectrum does not prove a clearer voice. Compare original, isolated stem, stretched stem and final mix at similar loudness before adding more processing. Do not claim to have listened based on numeric checks.
- Keep an exposed vocal reasonably prominent. Reduce competing layers before adding large presence/treble boosts. When fine stems sound fragmented, try a quiet broader accompaniment layer from a two-way split.
- Backing singers, lead singer and instruments are not always perfectly separable. Model labels and benchmark scores are not guarantees for a particular song. Do not stack coarse and fine alternatives as extra instruments and accidentally double the same content.
- Separate full-length original stems from edited timeline tracks. Stems share source zero; render tracks share project zero. Native separator outputs may be PCM16; edited WAVs are PCM24. MP3 is the listening copy. WAV avoids further lossy encoding but cannot restore missing source detail.
- Short sampled attacks, a quiet echo and a reversed swell can identify the second song before the drop. Keep them on their own track and bring them down when they distract from the opening.

## Verification and handoff

Each render checks finite samples, source limits, sample rate, aligned track lengths, individual-track clipping, mix headroom, WAV track-sum agreement, and decoded MP3 clipping/length. MP3 may contain up to one encoder frame of terminal padding; editing WAVs are exact. The renderer does not silently normalize the mix. If levels clip, adjust them deliberately, preserving the balance the user approved.

Hashes cover inputs, recipe and exported files. Corrupt or edited completed outputs fail verification before publication. Review replacement is atomic. The full mix and each track are saved before the preview is published. Reserve disk space for caches, stems and temporary renders; never remove source audio/models or unrelated caches to rescue a routine render. Inspect and remove only identified disposable task artifacts if necessary.

For Resolve/Fairlight, import every rendered `tracks/*.wav` onto separate stereo tracks at the same timeline start with faders at 0dB. Their sum recreates the WAV mix. These are prepared audio files; no Resolve native project or working Resolve MCP import has been verified. Inspect actual available tools and the user's running Resolve instance before promising automation.

Windows LMMS proved computer-keyboard sample playing/recording could work without hardware. Windows native playback felt better than the earlier WSL setup, but its UI did not suit the user. Continue remix practice in Resolve; retain LMMS/sample kits as an optional instrument-playing path. WSL files can be reached through `\\wsl.localhost\Ubuntu\home\ranveer\app\music-app\review`. Keep previews in the repo, not Windows Music folders.

The numbered one-off builders in `engine/scripts/` preserve earlier experiments. Use recipes for new iterations. The engine remains an audio preparation/rendering toolkit; it is not a live DAW, beat-choice algorithm, or automatic test of musical taste.
