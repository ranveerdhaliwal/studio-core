# Sample Desk on Mac and Ableton Live 12

## Use a private transfer

1. On the old computer, use **Export & FM-1 → Save settings** in your usual browser if you have custom kits, pad assignments or cut tuning. Keep that JSON beside the transfer. Browser settings are separate from the audio snapshot.
2. Copy the private ZIP and its SHA-256 sidecar from `transfer/` to the Mac. Use a drive that accepts files larger than 4 GB. Extract the ZIP to a local music folder with enough free space for both the archive and its contents. Keep the resulting Sample Desk folder together.
3. Use the audio directly in Live. The web app is optional. The archive includes a snapshot of the source code, personal workspace, review mixes, WAVs and SFZ maps. Keep it private. It excludes checkout secrets, job history, virtual environments, browser storage and model caches. Inventory.json identifies the source commit and checksums. Unavailable.json, if present, lists stale manifest references that had no corresponding file at build time. Check old project files for external or Windows-specific paths.

## Make a first beat in Live

Add the extracted **Ableton** folder to [Places](https://www.ableton.com/en/live-manual/12/working-with-the-browser/). Also add **engine/studio-shared** for all the source material.

- **Keys.** Put [Simpler](https://www.ableton.com/en/live-manual/12/live-instrument-reference/) on a MIDI track. Drag a WAV from **Ableton/Simpler** onto it. Try Fingerstyle Electric Bass. The filename gives the intended MIDI pitch of the recording. With the default mapping the file plays unchanged on MIDI 60. To align concert pitches set transpose to 60 minus the filename number, for example +12 for MIDI 48. Leaving it unchanged keeps a low bass near the center of a small controller. This is a single-note version.
- **Pads.** Add a [Drum Rack](https://www.ableton.com/en/live-manual/12/instrument-drum-and-effect-racks/) on another MIDI track and drop the 16 numbered WAVs from one **Ableton/Drum Rack** subfolder starting at C1, MIDI 36. Check the order and pad note assignments. The second bank starts at MIDI 44. Set each track's MIDI input channel to match your controller if you want to play both simultaneously. Arm the track, turn on the metronome and record a clip.
- **Full instruments.** For the original key and velocity zones, open the SFZ in each **Ableton/Multisamples** folder with a compatible plug-in such as [sforzando](https://www.plogue.com/products/sforzando.html). Keep its Samples folder beside it. The [Live 12 manual](https://www.ableton.com/en/live-manual/12/live-instrument-reference/) does not list SFZ as a native Sampler import. The plugin is optional and has not been installed or tested here.
- **Stems.** Start with one song and one separation pass in **engine/studio-shared/stems**. Turn off Auto-Warp Long Samples before importing aligned stems, hold Command while dragging them into Arrangement for separate tracks and line them up at the same start. Mute the full mix while playing split tracks. See [Ableton’s stem guide](https://help.ableton.com/hc/en-us/articles/360000843404-Importing-and-exporting-stems).
- **Other material.** Look in **sample-library/cuts**, **sample-library/free-starter**, **oneshots**, **loops**, **instruments**, **exports** and **remixes** under engine/studio-shared. The separate **review** folder holds listening copies. Save a new Live Set and use Collect All and Save before relocating referenced audio.

## Run Sample Desk on macOS

Install [uv](https://docs.astral.sh/uv/) and FFmpeg with ffprobe. Double-click **Open Sample Desk.command**. It sets up the locked Python 3.11 environment on first use, starts a local server and opens the browser. Internet access is needed for first setup. Use **Export & FM-1 → Restore settings** after the library loads. Connect MIDI in a browser with Web MIDI support, or play in Live.

A fresh Git clone has no audio. Restore the public sounds as described in README.md or use the private snapshot. To make a new private snapshot from a clean Git checkout, stop jobs and run `uv run python scripts/prepare_mac.py` from engine/. Output goes in transfer/ at the repository root. Keep or rename an older snapshot before rebuilding at the same commit.

## What still needs a Mac

The files are prepared for import. Native Live Sets, Rack presets, plugin installation, Core Audio latency, USB MIDI channels, sound quality by ear and Apple hardware testing are still pending. The browser can use existing audio without the optional NVIDIA separation stack.
