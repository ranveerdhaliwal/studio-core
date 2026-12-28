# Free sample library and keyboard kits

Updated 2026-12-27. **No paid sample subscriptions.** Prefer anonymous downloads;
do not create accounts or submit an email to obtain packs unless requested.
The agent runs these commands; the user chooses sounds by listening.

## Play the acoustic collection

The **Pitched** filter in [Sample Desk](http://127.0.0.1:8000/api/extractor#studio) groups 1,214 WAVs into 109 patches. The remaining 64 recordings are in **Percussion**. Use the kit menu for the four included kits. Search by kit or instrument name. The [expansion receipt](research/data/acoustic-expansion-2026-12-27.json) extends the initial selection with electric bass, clean and jazz guitars, upright and FM pianos, harpsichords, organs, thumb pianos and orchestral playing techniques. These are selected ranges of real instruments. Near the extremes the player stretches the closest recording. Long notes end when the recording ends.

| Try | Instruments |
| --- | --- |
| Electric instruments | Picked Electric Bass, Fingerstyle Electric Bass, Jazz Electric Guitar, Clean Electric Guitar, TX81Z FM Piano |
| Keys and resonant percussion | Kawai Grand, Knight Upright, Steinway B, Marimba, Vibraphone, Balafon, Tanzanian Kalimba |
| Plucked sounds | Spanish Classical Guitar, Concert Harp, Folk Harp, Dan Tranh, Plucked Double Bass, Plucked Violas |
| Bowed strings | Cello Section, Violin Section |
| Winds and brass | Tenor Sax, Clarinet, Flute, Alto Recorder, Harmonica, Trumpet, French Horn |

- Select a sound. The waveform and **Play** preview a representative note. Use the keyboard for the mapped instrument. Hold **Shift** while pressing letter keys for a softer touch. Steinway B, Marimba and the lower double bass have separate recordings for stronger strikes. MIDI velocity 80 and up selects that layer.
- Drag on the waveform to play a cut across the keyboard. **Full** brings the whole instrument back. Pads play the single assigned sound. Volume adjustments during keyboard playback leave the WAVs unchanged.
- **Instrument ZIP** contains the full original recordings, source credits and the default SFZ map. Unzip it first and keep the Samples folder beside the SFZ. For a custom cut or a tuned single sample use the existing export tab instead.

Run these from `engine/` on a new machine. Install 7-Zip for FreePats. The script also recognizes Windows 7-Zip from WSL.

```sh
uv run python scripts/restore_free_samples.py restore --acoustic
uv run python scripts/restore_free_samples.py verify --acoustic
```

Use `--provider VCSL`, `--provider VSCO-2-CE` or `--provider FreePats` for a subset. For an offline move copy `studio-shared/sample-library/acoustic/` including the original archive, then verify. Refresh the browser after a restore. Incomplete instruments stay hidden until all their files match the [receipt](research/data/acoustic-2026-12-26.json).

## Find and audition sounds

The [source ledger](research/projects/free-sample-sources.md) records 22 source
listings, Reddit communities, access gates and exact tested selections. Start with
SampleRadar/Sampletopia for beats, FreePats/SFZ Instruments for keyboard instruments,
and Producer Space for voice/FX. Review pack-specific terms and access when adding
another download; a site's whole catalog is not necessarily free.

Open `engine/studio-shared/sample-library/free-starter/index.html` in a browser.
It provides name/BPM search, source/type filters, level-matched previews and links
to untouched originals. This is an audition page, not a low-latency keyboard host.
Interactive browser testing remains unverified on this host.

The starter selection has **53 external sounds from nine sources** and **25 notes**
from the Tujhe Dekha Toh chop. The FreePats xylophone is a complete mapped instrument;
the sax and orchestral downloads are small selections, not complete installations.

## Verify and restore

From `engine/` with the existing environment:

```sh
.venv/bin/python scripts/restore_free_samples.py verify
.venv/bin/python scripts/restore_free_samples.py restore
# Optional: only one provider, to a chosen folder
.venv/bin/python scripts/restore_free_samples.py restore --provider freepats --root /path/to/library
.venv/bin/python scripts/build_sample_library_review.py
```

`verify` is read-only and offline. `restore` downloads missing successful entries
from recorded HTTPS URLs, checks size/SHA-256 before atomic replacement, and extracts
only recorded archive members. Matching files are skipped. Changed existing files
are preserved unless `--force` is explicitly supplied. Historical failed requests
are not retried automatically. Neither command installs software. RAR extraction
uses `7z`/`7zz` or the existing Windows 7-Zip via WSL.

Defaults use `docs/research/data/free-sounds-2026-11-03-*`. Options `--snapshot`,
`--receipts`, repeated `--provider`, and `--root` select another recorded collection.
If a URL expires or its content changes, review the source; do not silently accept
new bytes or overwrite the historical receipt.

The browser builder reads local `downloads.json` and `extraction.json`. It rebuilds
previews, catalog, tour and HTML, without networking. Use `--root` for a different
collection, `--no-kit` for external samples only, or `--kit PATH --kit-url SOURCE_URL`
for another song kit. New providers join the tour automatically. Original audio
keeps its original level and format.

## Add another pack

1. Record creator/pack/download URLs, date, access requirements, filtering, license
   evidence, local result and decision in the living source ledger.
2. Download a small selected pack/files under a provider directory in
   `engine/studio-shared/sample-library/`; keep the originals and license/readme.
3. Record `provider`, `url`, `page`, `date`, `state`, relative `path`, `bytes` and
   `sha256` for each successful download; retain version/tree hashes where applicable.
4. For archive selections record `archive`, exact `member`, output `path`, `bytes`
   and `sha256`. Extract only selected data files, not executables.
5. Decode/audition the selection and rebuild the browser. Copy the receipts into a
   new dated snapshot under `docs/research/data/` so Git preserves the evidence.
6. Publish requested listening demos in repo-root `review/` after audio checks.
   A successful decode is not proof of musical quality.

## Map to MiniLab keys

**The 25-note test already has its key assignments.** Load its `.sfz` in an
SFZ-compatible instrument plugin on a MIDI track. Select MiniLab as the MIDI input,
arm/monitor the track, and use octave controls to reach MIDI notes **40–64**.
No individual key needs MIDI Learn, and no WAVs need copying into the MiniLab.
Keep the SFZ and WAVs together. MP3s are listening copies; use WAVs for playing.

In Ableton, an alternative is loading the single tuned chop into **Simpler** on a
MIDI track. Calibrate tuning once against the intended note: importing a WAV does
not detect its original pitch. Use Classic mode for polyphonic playing and check
attack/release, velocity response and voice count. Simpler does not directly load
our SFZ map. An SFZ-compatible plugin preserves the existing map without hand-zoning.

Octave labels differ between DAWs; filenames use scientific pitch notation. The
root is **MIDI 52**, regardless of the displayed octave label. This 0.299-second
sample has no sustain loop: holding a key does not make it ring indefinitely.
Check latency, pitch, chords, velocity and octave reach in the first physical session.

User feedback on **2026-11-04**: the notes sound okay; physical-keyboard feel remains
untested. We have not verified this new kit in Ableton or on MiniLab hardware.

Use `scripts/build_sample_keyboard_demo.py --help` for another source, start/end,
source ID and a fresh kit name. Existing kits are preserved. It wraps the existing
multisample code and exports WAVs, SFZ, per-note MP3s, melody/chord demo and hashes.

## What Git saves

Git saves code, recipes, docs, source receipts, hashes and listening feedback.
`engine/studio-shared/` and `review/` stay ignored: **a push is not an audio backup**.
Keep a separate backup of those folders to preserve songs, stems, prepared recipe
inputs, kits and renders. Restore receipts can recover available free downloads;
they cannot guarantee future URL availability or restore every song-derived asset.
Do not force-add audio/model directories in a routine push.

## References checked 2026-11-04

| Exact source | Intended use | State / local result / next action |
| --- | --- | --- |
| https://www.ableton.com/en/live-manual/12/live-instrument-reference/#simpler | Sample controls/modes | `reviewed` official manual; hardware/DAW test pending |
| https://support.arturia.com/hc/en-us/articles/6194115886236-MiniLab-3-DAW-Integration | Controller setup candidate | `received`; URL failed; not relied on; find current official page during setup |

## Local verification — 2026-11-04

- Existing starter collection: 65 downloaded/extracted files verified by size/hash.
- Fresh offline FreePats restore: 21 files, including all 18 WAVs; second pass skipped
  every matching file. ZIP selection, mismatch preservation and path bounds are tested.
- Browser rebuilt with 53 external sounds and again with all 78 sounds; tour decoded
  peak stayed 0.59619. Interactive browser testing remains pending.
- Ruff passed; full engine suite: **125 passed**, 8 dependency/audio-analysis warnings.
  Initial sandboxed test run stalled; rerun outside the WSL sandbox completed in 12.63s.
