# Sample Desk

Sample Desk is a local browser studio for turning recordings into playable instruments and drum kits. Open a song, isolate a part, trim a sound, then play it with your computer keyboard or a USB MIDI controller. The Python engine also runs as a CLI and a local HTTP API.

![Sample Desk showing the clean electric guitar, waveform editor and two banks of pads](docs/sample-desk.png)

## Try it locally

Use Python 3.11, [uv](https://docs.astral.sh/uv/) and FFmpeg with ffprobe on your path. From the repository root, run the following in a terminal.

```sh
cd engine
uv sync
uv run studio serve
```

Open [Sample Desk](http://127.0.0.1:8000/api/extractor). The engine serves this page directly. On a configured Windows/WSL installation, double-click **Open Sample Desk.cmd** to start the engine and open the page. The Windows launcher uses the virtual environment in the WSL checkout.

**First session** — choose **Add audio**, select a local WAV and clear **Separate stems** for a quick import. In **Stems**, select **Edit** on the full mix. Drag over the waveform, turn on **Loop** and press **Play**. Use **Save cut** to add it to the library. No DAW, hardware controller or chat service is required.

- **Play an instrument.** Select a steady note, press **Detect note**, then play **A S D F G H J K**. Adjust the root note and tuning by ear.
- **Make a kit.** Drag a sound onto a pad or assign a waveform selection. Tap **1–8** to play, then switch between banks A and B. Named kits and tuning settings are saved in the browser.
- **Explore stems.** Solo, mute and seek synchronized tracks. Keep the original mix muted while playing its separate parts.
- **Export.** Download numbered WAVs for a DAW, SFZ keyboard and drum maps, a REAPER project or a compact SLOOP kit for the M-VAVE FM-1. The [workflow guide](docs/SAMPLE_DESK.md) covers MIDI mapping, backup and firmware compatibility.

## Play 109 pitched instruments and four pad kits

The [free bank](docs/SAMPLE_LIBRARY.md#play-the-acoustic-collection) includes 1,278 recordings. The 109 patches include separate playing techniques such as fingerstyle and picked electric bass. Restore once from `engine/`. The full download is about 1.81 GB. Install 7-Zip for FreePats guitar and bass archives, or select a smaller set with `--provider VCSL` or `--provider VSCO-2-CE`.

```sh
uv run python scripts/restore_free_samples.py restore --acoustic
```

Refresh and filter by **Pitched**. Try Jazz Electric Guitar with **A S D F G H J K**. Each key uses a nearby recording. Try Steinway B with and without **Shift** to hear the two playing strengths. **Instrument ZIP** exports the source WAVs and an SFZ map. [CC0 sources and checksums](docs/research/projects/free-sample-sources.md#instrument-expansion-and-mac-transfer)

Pick **Acoustic Drums**, **Hand Percussion**, **Bells and Metal** or **Orchestral Hits** in the Pad kit menu. Use banks A and B for 16 hits. Try playing bass with the letters and drums with the numbers.

![Hand Percussion with the cajon waveform and the first eight pads](docs/pad-kits.png)

## Take the library to Ableton Live 12

The [Mac transfer guide](docs/MAC_LIVE.md) covers first setup and how to move sounds into Live. From a clean checkout, run `uv run python scripts/prepare_mac.py` in `engine/` to build a verified private archive in `transfer/`. It includes the local workspace, review mixes, code, a Mac launcher and three folders for music production.

| Folder | What to use in Live |
| --- | --- |
| Simpler | One level-matched C per installed instrument |
| Drum Rack | Four numbered kits of 16 WAVs with the full bank installed |
| Multisamples | Original recordings and SFZ maps for a compatible player |

Use **Save settings** to move browser-only kits and tuning separately. Audio, local projects and the private transfer stay out of Git. Mac hardware and Live testing are pending.

![DAW export, browser settings backup and FM-1 tools](docs/desk-export.png)

## Optional setup

**Starter library** — the free collection has 53 external examples from nine sources. The personal song projects, audio files and firmware binaries stay local. To restore the public starter selection and build the catalog, use the following commands from `engine/`. Downloads include source archives, and the RAR selections require 7-Zip. See [source receipts and pack terms](docs/research/projects/free-sample-sources.md).

```sh
uv run python scripts/restore_free_samples.py restore
uv run python scripts/build_sample_library_review.py --no-kit
```

**Stem separation** — install the optional ML environment and keep the extra enabled when starting the engine. Separation downloads model weights on first use. The development setup uses Windows with Ubuntu under WSL and an NVIDIA GPU. macOS hardware testing is pending.

```sh
uv sync --extra ml
uv run --extra ml studio serve
```

**Video imports** use yt-dlp on your path. The [companion panel](panel/) and [DAW integrations](daw/) are separate from Sample Desk. The [remix guide](docs/REMIX_WORKFLOW.md) covers editable recipes, timing, fades and aligned WAV exports.

## Storage and development

Audio, models, projects, imported firmware and generated exports live under `engine/studio-shared/` by default. Override `STUDIO_SHARED_ROOT` in `engine/.env` if needed. Back up this directory and `review/` separately. Git tracks source code, recipes, documentation and verification receipts. Third-party samples and firmware have their own terms.

From `engine/`, run `uv run --extra dev pytest -q` for tests and `uv run --extra dev ruff check src tests` for lint. With the server running, explore the [API documentation](http://127.0.0.1:8000/api/docs).

- [Sample library and verification](docs/SAMPLE_LIBRARY.md)
- [FM-1 release inventory and checksums](docs/research/data/fm1-releases-2026-12-26.json)
- [Engine CLI and project notes](AGENTS.md)
- [Optional local generation backends](engine/src/studio_core/music3/README.md)
