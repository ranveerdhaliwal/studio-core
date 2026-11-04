# Manual remix workflow review

Reviewed on 2026-10-10 against commit `23040a2cd752154afd6f4cce3678f29c56d5fa10` and the existing working tree. The goal is to choose pieces from different songs, manually arrange them, and play sampled sounds from the computer keyboard. Buying a MIDI keyboard or a paid DAW is unnecessary for the first proof. Full-song generation is outside this goal.

The engine can prepare audio, and a local remix render already exists. The missing proof is selecting a sound, playing it responsively, recording a performance, and reopening an editable arrangement. The immediate path is to test a sampled instrument in LMMS, then improve the engine where that session exposes friction.

**Follow-up on 2026-10-10:** the user chose a simpler Saun Di/Tupac example. Existing LMMS 1.2.2 opened Southern Nights successfully, then loaded the new two-song project. A vocal syllable instrument produced live audio, keyboard events recorded four notes, and those saved notes rendered audible output. WSLg audio required a scoped launcher using system PulseAudio libraries. The main sketch is open with a blank recording lane; the user still needs to judge the remix, actual keyboard feel, and rap phrasing. See the [test ledger](../research/projects/saun-di-tupac-remix.md). The findings below describe the earlier repository audit, including limitations that still apply to the custom panel and automatic harvest.

## Verified progress

| Evidence | Result |
| --- | --- |
| Existing engine test suite | 101 passed, 8 warnings; 11.67 seconds |
| Ruff on `src tests` | All checks passed |
| Doctor with uv on PATH | 20/23 passed; CUDA separation dependencies pass. Remaining failures concern RAVE, ACE-Step fixture, and Music 3, which are outside the requested workflow. No new separation was run. |
| Audio library | Seven ingested songs, seven stem sets, five export folders |
| Manifest audit | Eight missing backing-vocal loop files in Saun Di; other recorded asset paths exist |
| Saved keyboard kit | One kit, `wyclef_chop01`, with 25 WAV zones. Its README says C3 was assumed because pitch detection failed. |
| Existing remix | `C:\Users\ranve\Music\southern-nights-remix\southern-nights-remix.mmp` combines Southern Nights and Wyclef material. All six referenced sample files exist beside it. |
| Existing rendered WAV | About 80.84 seconds, stereo, 44.1 kHz, PCM16; peak 0.99557 and no samples at or above 0.9999 in absolute amplitude. These measurements do not establish musical quality or the application's ability to reopen the project. |
| Keyboard performance in that project | Zero instrument tracks and zero note events. All four tracks contain audio clips. |
| Browser build | `panel/node_modules` and `panel/dist` are absent; no frontend build or browser playback test was performed. |

The last implementation commit (`14c7e3f`) added SQLite job history, atomic manifest writes, and scoped asset cleanup. Those are useful reliability changes, but they do not add manual chopping or keyboard playback. The latest commit (`23040a2`) added research cards. Existing uncommitted documentation was preserved.

## Findings affecting the workflow

### Playback and sample selection are missing from the panel

`panel/src/App.tsx` exposes Upload, Stems, Generate, Timbre, and Patterns. `panel/src/views/StemsView.tsx:46` displays stem names and filesystem paths. It has no audio preview, waveform, sample selection, or keyboard instrument. The API has no endpoint for streaming an authorized asset to a browser. A source ID and a WSL path are insufficient for browser playback.

The engine has harvest and multisample endpoints, but the frontend client does not expose them. The main interaction the user wants is therefore unavailable in the app even though parts of the backend exist.

### Stem loops use incompatible timing

`engine/src/studio_core/harvest.py:93` estimates tempo separately for each stem. It starts at that stem's first estimated beat, then advances by a fixed duration calculated from the estimated BPM. It does not detect the first beat of a bar, follow later beat positions, time-stretch audio, or share a corrected grid across stems.

Measured examples from saved manifests and audio:

- Southern Nights drums and instrumental loops use 95.7 BPM; bass loops use 94.0 BPM and begin at 0.302 seconds. The bass files are about 92–93 ms longer than two bars at 95.7 BPM. Eight uninterrupted repetitions would accumulate roughly 0.74 seconds of excess length; retriggering every two bars would instead truncate or overlap them depending on the player.
- Chandigarh loops use 87.6 BPM for drums, 172.3 for other/vocals, and 52.2 for bass, with different start offsets.
- Wyclef's bass loop grid is 120.2 BPM while the drum grid is 99.4 BPM.

Needed: one manually correctable source beat grid, a chosen downbeat, selection boundaries, and a target project tempo. For songs with changing tempo, preserve or correct beat positions locally. Wrap an existing stretching library when converting a selected loop to the project tempo. Persist the source timing and any conversion with the sample.

### Automatic harvest does not implement choosing the desired passage

`harvest.py:80` retains the loudest onset slices, with a default maximum of 16 and a default length cap of one second. `harvest.py:106` takes the first eight consecutive loops from its starting beat. These are suggestions; they need not contain the hook or phrase the user wants. There is no manual start/end selection workflow in the CLI/API/panel.

Needed: audition the original or stem, choose exact bounds, adjust the attack and tail, add short fades, name the sound, and retain its source ID/stem/timestamps. Samples from several sources should be collected into one saved bank.

### Repitching is not proof of correct musical tuning

`engine/src/studio_core/multisample.py:134` falls back to C3 when pitch detection fails. The only saved kit used this fallback. A key labelled C3 can therefore play an unidentified original pitch. The README discloses the assumption, but the workflow still needs a verified note or deliberate untuned playback mode.

The implementation also loads mono audio at line 128, so generated zones discard stereo information. The two existing kit tests cover a synthetic sine wave and output-file existence; they do not demonstrate real musical tuning, stereo preservation, or host playback.

Support two distinct uses:

- **Chop bank:** each key triggers a different drum hit, vocal phrase, chord, or hook. Preserve its original pitch unless the user changes it.
- **Melody instrument:** keys transpose one clean tonal sample. Confirm the root note manually or with a reference tone, and test a modest range before extending it.

A chord or mixed phrase can remain a useful chop even when it cannot be assigned one reliable fundamental note. Audio-to-MIDI transcription is optional for this workflow.

### The handoff needs practical validation

`export_ableton` copies one source's assets into folders; it does not create a playable instrument or a cross-song project. The existing LMMS project and WAV are external local artifacts, not outputs of a project/session workflow in the engine. The saved project references relative sample paths; opening it in the installed LMMS version remains an acceptance check.

LMMS offers a free route for this proof. Its AudioFileProcessor accepts WAVs and plays a sample at different pitches, changing playback speed and length as it does so. The instrument window accepts computer keyboard notes. Use a short sample to prove melodic playback; use separately prepared loops when fixed timing matters. [AudioFileProcessor](https://docs.lmms.io/user-manual/instruments/audiofileprocessor), [Instrument window](https://docs.lmms.io/user-manual/jp_2/3-navigating-lmms/3.6), [LMMS FAQ](https://docs.lmms.io/user-manual/getting-started/faq)

### The documentation overstates completion

`docs/STATUS.md` says no sketch exists, but a project and rendered WAV dated October 4 are on disk. `README.md` says the build is complete, although manual selection and playback are missing. Older guides center MiniLab/Ableton and call 99.4 versus 140–150 BPM a half/double-time relationship; those numbers are not related that way. Treat those tempo values as unverified estimates rather than instructions for a project.

The Saun Di manifest also records eight missing `backing_vocals/loop_2bar_123bpm_*.wav` files alongside newer backing-vocal loops. Audit and reconcile those records before presenting the library as complete; do not delete surviving audio as part of a documentation review.

## Smallest useful proof before purchases

1. Open the existing Southern Nights/Wyclef project in LMMS. Confirm it finds its samples, plays, saves, and reopens.
2. Choose one sound the user likes from a stem. Load that original WAV into AudioFileProcessor, set its bounds and base note, and play it with the computer keyboard. A synth such as TripleOscillator would prove key input but would not prove playing a harvested sound.
3. Record a short melody or rhythmic performance over the existing arrangement. Check key releases, repeated notes, simultaneous notes, responsiveness, and the usable pitch range. Save, reopen, and export it.
4. Add a second source's chosen chop and manually change the arrangement. Confirm that loops remain aligned over at least 16 bars and that any intended transposition fits by ear.
5. Let the user judge the sound and editing experience. The purchase gate is a repeatable session they enjoy, with a recorded keyboard part and an editable project, rather than more generated asset files.

No ML downloads are needed for this proof. Existing stems are enough. Leave Music 3, YuE2, ACE-Step generation, RAVE, and vocal tuning out of this milestone.

## Bounded implementation after the proof

Build a small sampling workspace around the existing engine; keep arrangement in the chosen DAW initially:

1. Serve manifest-authorized audio and let the user preview and save manually selected ranges with fades and provenance.
2. Add a bank containing sounds from multiple songs, with names and persisted key assignments.
3. Add computer-keyboard playback in chop and melody modes. Preload audio, handle key-up/blur/repeated keydown, and expose gain, root, octave, and playback behavior. Measure responsiveness on this machine.
4. Save a corrected common beat grid and convert chosen loops to a project tempo using an existing library.
5. Record note events for export to the DAW, and save the bank/settings so the session survives reopening.

Prefer this only if the LMMS session reveals a need for integrated selection and auditioning. LMMS may already cover enough of the desired interaction to avoid building a second arrangement application. A persistent free DAW can be evaluated first; if needed, Ableton's 30-day trial offers saving/exporting and computer-keyboard MIDI playback without buying hardware. [Trial](https://www.ableton.com/en/trial/), [Keyboard MIDI input](https://www.ableton.com/en/live-manual/12/routing-and-i-o/#playing-midi-with-the-computer-keyboard)

## Verification limits

Engine tests used the existing environment without dependency synchronization. Runtime versions: Python 3.11.15, uv 0.11.20, pytest 9.1.1, Ruff 0.15.22, librosa 0.11.0, soundfile 0.14.0, numpy 1.26.4, audio-separator 0.30.2, and torch 2.12.1+cu130.

The audit inspected manifests, WAV headers/data, kit metadata, project XML, frontend/API code, and recent commits. It did not audition the music, open LMMS, measure interactive latency, or verify that the saved WAV was rendered by LMMS. GUI playback and musical quality remain part of the proof above.

Source identities, verification states, and artifact hashes are recorded in [the reference ledger](../research/projects/manual-remix-workflow.md).
