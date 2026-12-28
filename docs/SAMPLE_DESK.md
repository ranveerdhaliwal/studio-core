# Sample Desk and the FM-1

In Windows Explorer, open the repository folder in WSL and double-click **Open Sample Desk.cmd**. Keep using the same browser profile and address for saved kits. Your WAV cuts are on disk. Kit assignments and remembered root and tuning for saved cuts live in this browser.

## First five minutes

1. In [Studio](http://127.0.0.1:8000/api/extractor#studio), tap **1–8** for the current pad bank. Try **B** for eight more. The white piano keys start at **A S D F G H J K**. **W E T Y U** play the black keys. Use **−** and **+** to shift by an octave.
2. Search for `120` and select the SampleRadar beat. Press **Loop**, then **Play**. Drag across the waveform to isolate a hit. Press **Zoom** and refine the In and Out times in seconds. **Space** starts or stops the selected region. **Full** resets the selection.
3. **Save cut** makes a separate 24-bit WAV under `engine/studio-shared/sample-library/cuts/`. Choose **My cuts** to find it again. Drag a library sound onto a pad, or click a pad and choose **Assign to pad** for the current selection. **Save kit** remembers both banks. Choose **Starter pads** to recall the example.
4. For a pitched instrument, choose a steady note such as a FreePats xylophone. **Detect note** estimates the pitch of the first three seconds of the selection. Set **Root** manually when an overtone, chord or drum confuses it. Use **Tune** to adjust by cents, with 100 cents per semitone. Tune applies to the instrument preview and instrument exports. Pads use the recorded audio. Save a cut after tuning to remember its settings.
5. **Connect MIDI** uses browser MIDI permission in Chrome or Edge. The desk listens for pad notes 36–51 on channel 10. The other notes play the pitched instrument. Configure the controller accordingly if its preset differs. The on-screen grid mirrors the 2 × 4 banks, with the first four pads on the bottom. Release the MIDI input by closing this tab before opening a device editor.

## Editing a song

Use **Add audio** for a local recording or a video link. Choose **Separate stems** for the full pipeline. Previously processed tracks appear under [Stems](http://127.0.0.1:8000/api/extractor#mixer). Allow time to decode all waveforms. **M** mutes a layer and **S** isolates one or several. Click anywhere on a waveform to seek all tracks together. **Edit** opens that part in Studio.

For a normal four-stem mix, the app starts with drums, bass, vocals and other. To audition the finer split, mute Other and unmute Other instrumental and Backing vocals. The original full mix is also available to solo. Mixing the full song with its separated parts will double up the audio.

## Moving sounds to another machine

See the [Mac and Live 12 guide](MAC_LIVE.md) for the complete transfer. Use **Save settings** and **Restore settings** on the export tab to move browser-only kit layouts and tuning separately.

Open [Export & FM-1](http://127.0.0.1:8000/api/extractor#export). **Download DAW kit** makes a ZIP. Extract the whole folder to keep its relative paths intact. A starter example is at `engine/studio-shared/exports/Desk-starter-DAW.zip`.

- **Ableton Live** — drop the numbered WAVs onto Drum Rack starting at MIDI 36. For sparse kits, match each file's MIDI number. On another MIDI track, drop Instrument.wav into Simpler Classic. Follow the included Read me for transposition. Save this as a Live template after configuring the controller.
- **FL Studio** — load the pad WAVs into FPC and the instrument WAV into a Sampler channel. Set the sample's root. The ZIP includes a JSON record of the original cuts and assignments.
- **SFZ** — load Keys.sfz and Akai pads.sfz in separate compatible players to map pitches and hits. The instrument uses one pitched WAV. The pad kit uses an independent file for every occupied pad.
- **REAPER** — open Sample desk.rpp to edit the WAVs on individual tracks. The first track is audible and the rest start muted.

Cuts can be up to ten minutes. Instrument exports use up to 60 seconds and pads may total three minutes. For longer material, use the full WAV link in Stems. The app keeps the sample library independent of the DAW.

## Moving sounds to SLOOP

The local folder is `engine/studio-shared/fm1/` in the repository. It contains the frozen releases, two editors, factory V16, a backups folder, a xylophone WAV and **Desk-starter.zip**. [Try the SLOOP emulator](https://sloppyloops.io/hub/m-vave/fm-1/sloop) before connecting hardware.

1. For a drum set, download the ready-made starter ZIP or choose **Download drum ZIP**. The desk targets one user slot for portability. An over-capacity kit requires shorter cuts or **Fit tails**, which trims the longest tails with a 10 ms fade on the exported copies.
2. Open the local `sloop-editor-2.8.5.html` in Chrome or Edge, or use the [SLOOP editor](https://isod89.github.io/sloop-fm1/webapp/editor/). On **Drum kit**, start with an empty draft and use **Open ZIP**. Check all lanes. ZIP names follow the editor's lane labels, so a custom sound can have a different name on your pad. Choose a free single USR slot explicitly. The editor can default to the paired USR3+4 destination.
3. For a pitched sample, choose **Download tone WAV** and open it under **Samples** in the editor. The filename includes its root, with MIDI 60 labeled C4. Check that note before using a free slot. Check the sound on the FM-1 and save a backup.
4. Record SLOOP's stereo master to your DAW over USB. For separate audio layers, solo and record each track in turn. The editor can also export MIDI sequences for editing.

### Switching firmware

Start with SLOOP for beatmaking, Clipper for chopping and Hortator for finger drumming. Use the release links in the shelf for each project's current instructions and device compatibility. SLOOP 2.8.5 covers the newer UC25HQ80 flash revision. Other builds require their own checks.

Before changing firmware, confirm that the device is an FM-1, note the installed version and save sounds, projects and settings with that firmware's own editor. Keep dated, version-labeled backups in `fm1/backups/`. Firmware projects use different backup formats. Check for a supported return path before switching.

For SLOOP, follow the [maintainer's installer](https://isod89.github.io/sloop-fm1/webapp/installer/) with one FM-1 on a direct USB data cable, stable power and other MIDI apps closed. A live installer can serve a newer build than the local file. Verify its displayed version before proceeding. Leave the device connected through restart. Restore only backups compatible with the installed firmware.

For factory recovery, the SLOOP maintainer documents [M-UPGRADE](https://www.m-vave.com/download) with the saved `stock-V16/FM-1.fwsc`. If the updater cannot see the device, follow the [documented recovery path](https://github.com/isod89/sloop-fm1#going-back). Sample Desk only supplies files. Device writes happen in the chosen manufacturer's or project's tool.

[Release sources, checksums and download counts](research/data/fm1-releases-2026-12-26.json) are tracked in Git. Keep a separate backup of the ignored local files and exported audio.
