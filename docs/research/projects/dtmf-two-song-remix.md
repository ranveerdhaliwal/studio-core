# DTMF two song remix for Resolve

Received 2026-10-16. Prepare full-length, synchronized WAV stems for manual arrangement in DaVinci Resolve. Make an optional test using music from source 1 and vocals from source 2, retaining selected wordless intro vocals from source 1. Keep previews and deliverables in the repo.

| Exact source | Date received | Intended use | Verification status | Local test | Decision / next action |
| --- | --- | --- | --- | --- | --- |
| https://www.youtube.com/watch?v=4X4uckVyk9o | 2026-10-16 | Source 1 music; optional wordless intro | reviewed; downloaded metadata confirms Bad Bunny DtMF lyrics video | tested; 4-stem, fine_other and 6-stem GPU passes completed | adopted; full stems and shortened test exported |
| https://www.youtube.com/watch?v=j-447NaiBJs | 2026-10-16 | Source 2 vocals | reviewed; downloader confirms Scott Mckenzie San Francisco official HD video | tested; 4-stem, fine_other and 6-stem GPU passes completed | adopted; first verse used, full stems exported |
| https://www.tracktion.com/products/waveform-free | 2026-10-16 | More modern free DAW alternative | reviewed; official current product page | not installed/tested | candidate; recommend for later music creation |
| https://www.blackmagicdesign.com/products/davinciresolve/fairlight | 2026-10-16 | Existing editor for manual stem mixing | reviewed; official product page | package validated and Windows UNC access verified; Resolve GUI import not performed | adopted as requested handoff target |


## Arrangement steering

2026-10-16: User requests the original DtMF opening, an earlier jump to the main beat, then the first San Francisco vocal verse. Switch back to DtMF's Debí tirar más fotos hook immediately after the first gentle people there line, rather than using the entire San Francisco vocal. Full untrimmed stems remain the main manual-editing deliverable.

Local sources now verified by downloaded metadata: source 1 Bad Bunny DtMF (Letra), 240.326531s; source 2 Scott Mckenzie San Francisco (Official HD Video), 215.806259s. Both ingested at stereo 44.1kHz PCM16. Existing stem audit found 54 WAVs and no MP3 stems before this run.

Automatic Spanish captions for source 1 were downloaded to studio-shared/sources/4X4uckVyk9o.es.json3 (English translation also present); source 2 supplies no requested captions. Captions are candidate timing evidence, cross-checked with local vocal audio and speech recognition. Installed faster-whisper 1.2.1 in uv's isolated temporary environment, leaving the engine environment untouched; used already-cached Systran/faster-whisper-large-v3 commit edaa852ec7e145841d8ffdb056a99866b5f0a478 on CPU int8. Model source https://huggingface.co/Systran/faster-whisper-large-v3/tree/edaa852ec7e145841d8ffdb056a99866b5f0a478 and wrapper https://github.com/SYSTRAN/faster-whisper/tree/v1.2.1: received 2026-10-16; local installed/cached identity verified, local phrase identification tested, adopted as boundary guidance. Word timestamps in singing were imprecise, so vocal energy is used to retain the sustained final word through approximately 58.8s and stop before the next phrase around 59.9s.

https://www.bitwig.com/overview/ — received/reviewed 2026-10-16 as a more modern paid DAW candidate; official page reviewed, no local install/test, deferred while the user practices in Resolve.


## Tested deliverables

- Package: `engine/studio-shared/remixes/dtmf-san-francisco/`. Twelve full-length six-stem WAVs (six per song), plus twelve alternative coarse/fine WAVs and two original references. Every file in each song retains identical sample count, stereo channels and 44.1kHz rate. Native separator output is PCM16; arrangement renders are PCM24. No original stem was stretched, trimmed or pitch-shifted. Four-stem and refined variants are alternatives, not additive layers on top of the six-stem set.
- DtMF has 10,598,400 frames / 240.326531s. San Francisco has 9,517,056 frames / 215.806259s. The export uses verified hard links to library audio to avoid redundant storage on the nearly full WSL filesystem; library audio must be treated as immutable, and destructive external audio editing should use a separate copy. Resolve timeline editing is nondestructive. No unrelated files were removed to make room.
- GPU passes: audio-separator 0.30.2, PyTorch 2.12.1+cu130, RTX 5070; coarse htdemucs_ft, Kim_Vocal_2 on other, and htdemucs_6s for guitar/piano. New six-stem checkpoint was downloaded by the existing supported wrapper. https://github.com/facebookresearch/demucs received/reviewed 2026-10-16; primary model documentation reviewed, local six-stem output tested, adopted as editable estimates. Piano/guitar labels do not prove isolated true instruments; bleed can remain.
- Test backing uses coarse drums/bass plus Kim-refined other_instrumental. DtMF vocals plus refined backing_vocals appear only in the opening and hook. This omits the main DtMF words under Scott's verse. Scott uses coarse vocals, source **22.45–59.40s**, preserving the final sustained word and ending before the next phrase.
- Measured DtMF drum period **0.5309644845s / 113.0019 BPM**. Original drop **50.466042s** becomes **17.85s** after retaining the opening. Repeat the first eight instrumental beats once to provide room for Scott's entire phrase. Scott is continuously retimed through every eighth measured source beat using existing Rubber Band **3.3.0+dfsg-2build1**, finer offline engine, pitch ratio **1.0**, formants preserved; no transposition. Numeric key estimates disagreed across stems, so no automatic key correction was applied.
- Scott's edited clip ends at **52.978866s**. DtMF hook source **82.323911s** returns at project **53.955585s**; hook continues through source 119.1s with a one-second final fade. Test duration **90.731678s**. Exact sources, hashes, edit list and source-to-project warp anchors are in arrangement.json; edit_points.csv lists user-facing cue times.
- Five stereo WAVs in `03_test_remix_tracks/` begin at the same timeline zero and sum to test_remix.wav at unity faders. Quantization residual maximum **4.768e-7**. WAV peak **0.88000**, decoded MP3 peak **0.87039**, finite audio, no clipping. Verified silence outside Scott's intended window and no DtMF vocal track during that verse. These are objective checks; musical blend and separation quality still need user audition.
- Builder `engine/scripts/build_dtmf_san_francisco.py`: Ruff passed, idempotent skip passed. Library sample counts/rates/paths validated and source/export SHA256 matches checked. No core engine dependencies or defaults changed. Source inventory and results saved in package arrangement.json and verification.json.
- Windows PowerShell Test-Path returned True for `\\wsl.localhost\Ubuntu\home\ranveer\app\music-app\engine\studio-shared\remixes\dtmf-san-francisco`. Explorer was invoked on that folder. A native Resolve project was not created or imported; START_HERE.txt provides the separate-track import steps. User runs no terminal commands.
- Current decision: `tested`, `adopted` for manual remix practice; subjective timing, transitions, balance and residual bleed remain editable. Previews stay only inside the repo.

### Exact local model and source identities

- `htdemucs_ft.yaml` SHA256 `69470b8c1bbd674437b51bc9fb491327a10ab0396b702c93389b9cf750016346`.
- `f7e0c4bc-ba3fe64a.th` SHA256 `ba3fe64ae8ef66ac9a4857222ce48efbdc5eb3ad375cb79dd13debee5aaa4066`.
- `d12395a8-e57c48e6.th` SHA256 `e57c48e6b0e38af4f7118d7bd08c49f0a0c0edf7d09143bdd902ea0d237303e6`.
- `92cfc3b6-ef3bcb9c.th` SHA256 `ef3bcb9c8b40d14ae5d51b6db2587339cc12c6b77c0be151ce6d69002e087bf2`.
- `04573f0d-f3cf25b2.th` SHA256 `f3cf25b222c4eed7cd49dd8b2c9597d50c18bd154090f7b919cfa5f93cf22c49`.
- `htdemucs_6s.yaml` SHA256 `207405151270af8fd81c2373c25d27950916682ac91dca7884a11ce13dad6f58`.
- `5c90dfd2-34c22ccb.th` SHA256 `34c22ccb381c6f9fdbf324f04e1e2fe21aaaf293f5ded163a162697ff9a02ddd`.
- `Kim_Vocal_2.onnx` SHA256 `ce74ef3b6a6024ce44211a07be9cf8bc6d87728cc852a68ab34eb8e58cde9c8b`.
- Source `Bad Bunny - DtMF (Letra) [4X4uckVyk9o].mp3` SHA256 `11fa84455e734579a62f6c4a3ee25ba5f28b05a56d955361fec1d49a3e5fc34e`.
- Source `Scott Mckenzie - San Francisco (Official HD Video) [j-447NaiBJs].mp3` SHA256 `7dc9602a27384ee03e26eb49e2662024e90d342d8351868cba525866d7ae5203`.
- Preview SHA256 `5a81e49d1f1e6806dfd09586bc98e3a41270bdf3d56e7adda11c7805259dfb90`.


## Layered revision requested on 2026-10-16

User reports the San Francisco vocal sounds muffled and asks for a slightly faster delivery, audible San Francisco instruments during its verse, and a vocal/instrument blend under the immediate DtMF hook repeat with the backing singers. Clarification: keep Bad Bunny's first hook delivery; begin the overlap on the repeat immediately after it, not the later outro chorus. State received; revised balance, phrase timing, and repeated-hook layer in progress. Preserve the first draft for comparison.


### Layered revision results

State `tested`, `adopted` as the next listening draft, 2026-10-16. Previous mix retained for comparison; all full-length stems remain available.

- Re-isolated the full San Francisco source using cached Kim_Vocal_2.onnx (same SHA256 recorded above), audio-separator 0.30.2 on CUDA. Completed in ~11s; full-length vocal registered as `kim_full_vocals`, pass `kim_full`. Temporary separator output used Windows Local Temp because WSL storage was nearly full; final vocal, alternative link, mix, tracks and preview are inside the repo. No previews were saved in Windows Temp.
- New Kim vocal presence/body energy ratio over source 22–59s **0.38198**, versus coarse Demucs **0.36302**; raw improvement is modest. The mix additionally uses 90Hz high-pass, -2.5dB at 320Hz, +3.5dB at 2.8kHz, +1.5dB treble and gentle 2:1 compression. Source recording detail cannot be reconstructed by EQ. Vocal gain increased; competing DtMF instruments reduced during Scott's sections.
- Four San Francisco phrases now occupy sixteen bars (**33.981723s**, about **3.37% faster than the first draft**), with separate phrase anchors. Rubber Band 3.3 finer engine still uses pitch ratio 1.0 and preserves formants. Original source cut remains 22.45–59.40s, including the sustained final word. This is an editorial phrase alignment, not a claim that each source drum hit lands on every DtMF hit.
- Added San Francisco six-stem guitar and light percussion during its first verse, with identical timing maps to the voice. Its bass/piano are omitted from the test. Source guitar was substantial (RMS 0.1152); piano was near-empty (RMS 0.00098), supporting guitar as the useful musical layer.
- First DtMF hook enters at **51.831727s** with Scott silent. Immediate repeat cue selected near source **100.25s**, guided by local lyric recognition and arrangement context, maps to project **69.757816s**. Guitar/percussion pickup returns there; Scott enters one beat later at **70.288780s** with the next two lines (source 59.65–78.45s). Those lines end at **87.279642s**. Both vocals are audible layers in that section; Scott's overlay is lower than his first verse. Final draft length **88.607823s**.
- Returning instruments use a source 59.08–59.65s pickup before the voice entry; their following source 59.65–78.45s section shares the voice's exact target start and timing map. Fixed an initial one-beat instrument offset before handoff.
- Seven independent stereo PCM24 WAV tracks in `04_layered_revision/tracks` sum to the rendered WAV at unity faders. Same timeline zero and length for all. Sum maximum residual **7.153e-7**; WAV peak **0.88**, decoded MP3 peak **0.88725**, finite samples, no clipping. Verified Scott is silent under Bad Bunny's first hook delivery and both voices appear during the immediate repeat; guitar and percussion are present in both requested sections.
- Rendered vocal presence/body ratio changed from **0.35541** to **0.91456**, and vocal/backing RMS ratio from **0.38708** to **0.59781** (backing includes the new instruments). These quantify brighter EQ and a more prominent voice, not perceptual certification of clarity. User listening remains the deciding test.
- Builder `engine/scripts/build_dtmf_san_francisco_layered.py`: Ruff and idempotent skip passed. FFmpeg filter options verified using installed FFmpeg 6.1.1 help. No new engine dependencies or core defaults changed.
- Automatic approval review initially rejected a forced rebuild because only ~40MiB remained free. The blocked rebuild was not executed. Identified the exact 23 cache directories and isolated environment created by this task's faster-whisper run, verified package metadata and absence of running transcription, then removed only that disposable task-created environment/package cache. Reclaimed **404.57MiB**; remaining **442.09MiB** before the accepted rebuild. Source files, existing models, engine environment and older cache entries were preserved. Cleanup inventory is in scratch-cleanup.json. Final rebuild then succeeded and all checks above passed.

- Clean source vocal SHA256 `427f835221d223888a9c03b6000b7413cdf33b5a000f79ba4284d6775a8fafdd`. Preview SHA256 `04b322556f5ad3df9a5282c28b01cabe84e936ad73734fafcc599e21e15ef239`.


### Smoother clip fades — 2026-10-16

User requested gentler San Francisco entrances/exits. State `tested`, `adopted` as revision 3 for listening; source URLs and source/model identities above remain applicable. Export: `engine/studio-shared/remixes/dtmf-san-francisco/05_smooth_fades/`.

- Applied installed FFmpeg half-sine (`hsin`) fade curves to both San Francisco appearances: vocals 0.30s in / 0.85s out; guitar and percussion 0.80s in / 1.20s out. Returning instrument pickup and following phrase share one envelope. Existing short source-edit fades remain underneath.
- Timing, pitch and interior samples retained. Four DtMF tracks verified byte-identical to revision 2. Seven PCM24 tracks remain aligned to time zero for Resolve. Their sum matches the revised WAV exactly; finite samples, WAV peak 0.88000035 and decoded MP3 peak 0.88729578, no clipping. Duration 88.607823s.
- Reproducible builder: `engine/scripts/smooth_dtmf_san_francisco.py`; Ruff passed. Previous revisions and full stems preserved. All previews stay in the repo. Next action: user audition of transitions.
- Preview SHA256 `2cb2ec5ac81e6cbde6c14014d98295fcf05bf05ba440b1d1ac45943461333c15`; parent revision preview SHA256 `04b322556f5ad3df9a5282c28b01cabe84e936ad73734fafcc599e21e15ef239`. Exact fade windows and validation saved in arrangement.json and verification.json.


### Entry A/B and blend balance — 2026-10-16

User reports a pause around 18s and requests two audition versions, then asks for slightly louder San Francisco vocals, quieter San Francisco backing, and smoother entrances/exits on both appearances. State `tested`, `candidate` pending user comparison. Same source URLs and model hashes above; no new separation or transposition.

Both candidates use +1.5dB San Francisco voice, -2dB San Francisco guitar/percussion. A advances the first San Francisco section by one beat (0.530975s), beginning at 17.319025s; first fades are 0.45s vocal / 1.0s instruments. B advances it by 0.12s, beginning at 17.73s, using 0.12s vocal / 0.35s instrument fades; the first audible syllable was estimated with 10ms RMS windows at 15% of the first two seconds' peak window RMS, targeting the documented 17.85s beat start. This is an energy estimate, not a perceptually verified lyric alignment. In both versions, the later overlap uses 0.55s vocal / 1.0s instrument fades; both sections fade out over 1.1s vocal / 1.5s instruments. Half-sine curves.

Seven aligned editable WAVs and full mixes for each candidate are in `07_entry_balance_comparison/`. Review MP3 copies use A/B labels in the repo-root `review/`; the old smooth review copy is preserved in `06_entry_comparison/previous_smooth_review.mp3`. DtMF remains unchanged, second overlap timing retained, pitch unchanged. Finite samples and no clipping in both WAV/MP3 outputs; duration 88.607823s. Ruff passed. Builder `engine/scripts/compare_dtmf_sf_entries.py`. Initial entrance-only renders remain in `06_entry_comparison/`, superseded for listening by the user's balance refinement.

- A - Earlier fade: WAV peak 0.916134; MP3 peak 0.914920; preview SHA256 `466c1948fb1cdf5403a23c5fc1277486d14bacca1a12871e7c3e19b1cdf4c58a`.

- B - Words on beat: WAV peak 0.906437; MP3 peak 0.890528; preview SHA256 `cfd6b0da01ec8d5bca28d327c9bba73ece4d36eadc64f400cc80ac4e0d466a7f`.


### A selected; quality rebuild, faster delivery and intro sampling — 2026-10-16

User selects A, reports degraded San Francisco sound relative to the original YouTube clip, requests slightly faster delivery and small San Francisco highlights before the beat. State `tested`, `candidate` for the quality change pending listening; A entrance is `adopted`.

- New research source: https://github.com/KimberleyJensen/Mel-Band-Roformer-Vocal-Model — received/reviewed 2026-10-16, primary model author documentation confirms vocal/instrumental separation. Used the installed audio-separator 0.30.2 model catalog entry `MelBand Roformer | Vocals by Kimberley Jensen`, filename `vocals_mel_band_roformer.ckpt`, rather than installing the upstream repo. Catalog benchmark claims were not treated as measured improvement on this track. Model reference https://huggingface.co/KimberleyJSN/melbandroformer/blob/main/MelBandRoformer.ckpt received/reviewed through the author's README; not independently downloaded.
- Wrapper model resolver uses release mirrors https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/vocals_mel_band_roformer.ckpt with fallback https://github.com/nomadkaraoke/python-audio-separator/releases/download/model-configs/vocals_mel_band_roformer.ckpt; exact mirror used was not emitted at normal log level. Registered local model SHA256 below is the tested identity. The normal wrapper downloaded ~913MB and extracted the complete 215.806259s source on RTX 5070 CUDA in ~19s (model loading/download ~21s). No dependency changes. Two full-length stereo 44.1kHz stems registered as `mel_roformer_vocals` and `mel_roformer_other`; existing stems preserved.
- Quality investigation: original source is nearly mono (side/mid RMS 0.01145 during source 22–59s); prior Kim vocal side/mid 0.00733. Earlier delivery also had a 320Hz cut, +3.5dB presence, treble boost and compression. These observations identify possible processing contributors, not proof of the perceptual cause. No clean studio vocal exists here to quantify separation fidelity.
- New mix uses fresh Mel-Band Roformer vocal and lighter processing (65Hz high-pass and +1dB at 2.8kHz, no compressor or treble shelf), matching the selected A's interior vocal RMS. Replaces guitar/percussion estimates with a quieter full accompaniment from the new two-way split, high-passed at 200Hz; target RMS is 85% of A's already lowered SF backing. No original-mix vocal bleed layer was added.
- Both SF passages rebuilt from unstretched source in one Rubber Band finer-engine pass, target anchor times divided by 1.03. Exactly 3% faster than A, pitch ratio 1.0, same first entrance at 17.319025s and second vocal entrance at 70.288780s. Phrase ends occur sooner; DtMF hook timing remains unchanged. Returning accompaniment pickup and following phrase rendered continuously under one smooth envelope.
- Three small instrumental intro chops from original SF source 4.41–4.73s / 8.75–9.07s, with quiet half-beat echoes, placed at about 7.23s, 11.48s and 14.66s; a reversed source 6.58–7.38s swell starts around 16.26s. All highlights stop before the 17.85s drop. Their separate track permits removal or editing in Resolve.
- Deliverable `08_natural_faster/`: full PCM24 WAV, 320kbps MP3, seven aligned WAV tracks, arrangement and verification. Latest MP3 copied to stable `review/DtMF x San Francisco.mp3`; A/B copies moved to the previous revision's `archived_review/`. Core DtMF track samples verified identical. No clipping, finite output, duration 88.607823s. Builder `engine/scripts/build_dtmf_sf_natural.py` passed Ruff. Subjective quality remains for user audition; no claim of perceptual verification.

- Model SHA256 `87201f4d31afb5bc79993230fc49446918425574db48c01c405e44f365c7559e`; config SHA256 `b958b29c8f7195f0d86bee6759a33980db675c4ecaf2fcaa80fa125828e6cd38`. New raw vocal SHA256 `478a86bf0f9265aec4aeba13ecb7a4c1fc2f1a013f9eb24e57ab912cd90625c7`; accompaniment SHA256 `9abe76fb6e953a9de80ffc4d4b991720c9eb38ea89a687d1a28173f2930693bb`.
- Final MP3 SHA256 `a12e764d0bb56754cd745e6ee90d6f726afa7d54eba26a3c80e9dc259f97373f`; WAV peak 0.877549, decoded MP3 peak 0.879818; no extra SF headroom attenuation needed.


### Fuller backing, quieter accents, faster delivery, fixed first words — 2026-10-16

User requests slightly quieter intro accents, slightly louder San Francisco background, another speed increase and a longer entrance without delaying the first verse's words. State `tested`, `candidate` pending listening. Source/model identities unchanged; no new source or model downloaded.

- New revision `09_faster_fuller_blend`: accents -2dB, San Francisco accompaniment +1.5dB relative to revision 8's source gains. Vocals retain prior gain and gentle EQ. Both SF passages accelerate another 4%, pitch ratio 1.0; source stems are warped directly, avoiding another stretch of the rendered mix. First 0.45s has a protected timing anchor; first 0.40s of delivered vocal samples are copied exactly with a 50ms transition into the newly rendered passage. Verified exact first-400ms equality after PCM24 export; first verse vocal start remains 17.319025s. Subsequent words move sooner as requested by the speed change.
- First San Francisco accompaniment starts 1.8s before the voice (15.519025s) using previously unused preceding instrumental source, with a 2.4s half-sine fade. This lengthens the musical entrance without pushing the first words back. Later accompaniment retains its group-repeat entrance and uses a 1.5s fade. Existing smooth fade-outs retained.
- Seven aligned PCM24 tracks, lossless mix, 320kbps MP3 and exact edit map saved. DtMF samples unchanged; all outputs finite and unclipped. Repo-root review MP3 updated under the same filename; revision 8 preserved. Builder `engine/scripts/refine_dtmf_sf_balance.py` passed Ruff.

- WAV peak 0.867881; MP3 peak 0.866852; track-sum residual 0.0; preview SHA256 `92e92e19e7f8f993799e5b302e376eed9fb9b188077eee1d53d21c90a8a8483d`.


### Reusable workflow migration — 2026-10-16

User requests all lessons captured in docs/code for this mix and future songs. State `tested`, `adopted` for the reusable workflow; no new musical change or separation model introduced. Existing source URL/model evidence remains above.

- Added strict versioned JSON recipes, `studio remix validate/render`, reusable Rubber Band wrapper, per-clip content caches, content-addressed render directories and atomic publication into repo-root review after validation. Track gains, shared speed, protected vocal entry, source/project anchors, musical preroll, half-sine fades, source chops/reverse/echo placements and light FFmpeg processing are explicit controls. Unknown fields, bad source bounds, sample-rate mismatch, clipping and changed outputs are rejected.
- Active recipe `engine/recipes/dtmf-san-francisco.json`; starter `engine/recipes/two-song.template.json`. Prepared DtMF backings and the approved first 0.45s vocal reference copied into local `recipe-inputs/`; raw SF model stems remain library inputs. Recipe has no dependency on running old numbered builders. Earlier Saun and other experiment scripts retained; only the common Rubber Band function was moved into the package and imported by the historical wrapper.
- Full recipe migration compared against revision 09: all four DtMF tracks and SF vocal sample-identical; SF music and accents differ by at most 1.1920928955078125e-7 each, summed mix at most 2.384185791015625e-7 (two PCM24 steps; RMS difference 1.2811484834292791e-8). Timing/shape unchanged. Evidence `renders/09c5eaf434fd49fb/migration-comparison.json`.
- Verified idempotent rerender, cache reuse for gain changes, source-content invalidation, actual 220Hz pitch preservation under 2x tempo, exact protected entry, aligned track sum, rejection of clipping/corrupt output before review publication, strict input validation and CLI validation. Full suite **114 passed**, with 8 existing third-party deprecation/audio warnings. Ruff passed. MP3 has 26 terminal padding samples on this long render; WAV tracks remain exact.
- Updated README, AGENTS, USER_GUIDE, PLAN pointers, STATUS, research index and new `docs/REMIX_WORKFLOW.md` with current intent, Windows/WSL keyboard lessons, source-quality caveats, model-selection distinctions, timing/fade pitfalls, Resolve handoff and no verified Resolve MCP claim. No generation setup, new dependency, commit or push.

- Reusable render fingerprint `09c5eaf434fd49fbbf32b87ed3e75534fc191785809027f6a45995cd5960d73a`; preview SHA256 `09925dad09d7467dcde18b19a7f3d6282d750a9e87424710a8b9796ac6c11655`. The verified recipe render now occupies the existing review filename.
