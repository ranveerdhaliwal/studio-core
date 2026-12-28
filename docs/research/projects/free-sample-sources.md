# Free sounds: sources, access tests and starter library

Received and checked **2026-11-03**. User wants actual instruments, beats and unusual
sounds, no paid subscriptions; download small selections without accounts where
possible, and turn a sound from an existing song into a keyboard test. This is a
broad living directory, not an exhaustive inventory of the internet.

## Instrument expansion and Mac transfer

Received and reviewed 2026-12-27. The [expansion ledger](../data/acoustic-expansion-2026-12-27.json) stores exact download URLs, sizes, member paths, mapped note or pad, release or Git object IDs and SHA-256 checksums. Each row belongs to the following tested selections. These counts describe patches, including separate playing techniques and registers.

| Source and use | Verification, local test and decision |
| --- | --- |
| [VCSL](https://github.com/sgossner/VCSL) keys, winds, traditional instruments and percussion | CC0 at `7f9e4b50cf48d03092cbcb8091c77bc67cd81409`. Tested and adopted 561 additional WAVs, 46 pitched patches and 64 pad hits. |
| [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE) orchestral techniques | CC0 at `52ceb8232052f43e60090dbdccc6eff7d0252ac2`. Tested and adopted 407 additional WAVs across 39 patches. |
| [FreePats electric bass](https://freepats.zenvoid.org/ElectricGuitar/clean-electric-bass.html) finger and pick | Publisher CC0, Yamaha RBX 2019-09-30. Tested and adopted 25 WAVs using the original SFZ root assignments. |
| [FreePats electric guitar](https://freepats.zenvoid.org/ElectricGuitar/clean-electric-guitar.html) clean and jazz | Publisher CC0, FSBS bridge small 2026-08-07. Tested and adopted 26 WAVs. Using one-shot playback without the publisher’s sustain loops. |

Git blobs matched the pinned trees. Checked finite PCM data and spectral peaks, adjusted octave labels on six patches, and verified the combined bank of 1,278 WAVs plus five archives against hashes. Played every patch and all four pad banks of 16 hits in headless Chromium. Settings export and restore passed a round trip. Musical preferences, timbre, individual tuning by ear and controller response remain pending.

Reviewed on 2026-12-27 for Live 12 on macOS. These are compatibility references, not local Live tests.

- [Live 12 instruments](https://www.ableton.com/en/live-manual/12/live-instrument-reference/), [Racks](https://www.ableton.com/en/manual/instrument-drum-and-effect-racks/), [sample formats](https://help.ableton.com/hc/en-us/articles/115001134410-Supported-sample-formats), [browser](https://www.ableton.com/en/live-manual/12/working-with-the-browser/) and [stem import](https://help.ableton.com/hc/en-us/articles/360000843404-Importing-and-exporting-stems). Adopt WAV folders for Simpler, Drum Rack and aligned stems. Tested local WAV preparation and private archive checks. Live and Mac testing pending.
- [Plogue sforzando](https://www.plogue.com/products/sforzando.html) is a candidate for mapped SFZ playback on Apple silicon. No installer downloaded. Test with the Mac later.
- [Live licensing](https://help.ableton.com/hc/en-us/articles/17233184171036-Rent-to-own-FAQ) and [editions](https://www.ableton.com/en/live/compare-editions) reviewed for context. No purchase, plan selection or installation.

## Acoustic instruments

Received and reviewed 2026-12-26 for natural, playable sounds without accounts or subscriptions. **Tested and adopted** as an optional bank. The [machine-readable ledger](../data/acoustic-2026-12-26.json) records every selected HTTPS download, Git tree and license URL, upstream commit and blob IDs, archive members, byte sizes, SHA-256 values, key centers, playback gain and tuning. The statuses below apply to the listed selections only.

| Source and intended use | Verification and local result |
| --- | --- |
| [Versilian Community Sample Library](https://github.com/sgossner/VCSL) for acoustic keys, plucks, percussion and winds | CC0-1.0 at `7f9e4b50cf48d03092cbcb8091c77bc67cd81409`. 117 recordings in 11 instruments. Matched Git blobs. License SHA-256 `a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499`. |
| [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) for orchestral strings, woodwinds and brass | CC0-1.0 at `52ceb8232052f43e60090dbdccc6eff7d0252ac2`. 94 recordings in eight instruments. Matched Git blobs. License SHA-256 `36ffd9dc085d529a7e60e1276d73ae5a030b020313e6c5408593a6ae2af39673`. |
| [FreePats Spanish classical guitar](https://freepats.zenvoid.org/Guitar/acoustic-guitar.html) for a closely sampled plucked instrument | CC0, [SFZ release 20190618](https://freepats.zenvoid.org/Guitar/SpanishClassicalGuitar/SpanishClassicalGuitar-SFZ-20190618.7z). Extracted 48 WAVs and checked the publisher's key map. Verified selected-member restore with 7-Zip. |
| [FreePats piano options](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html) | Reviewed as a candidate for another piano. Deferred pending feedback on the Steinway. No audio downloaded or tested from this page. |

**Local evidence** — 260 files passed offline verification, including the guitar archive. Spectral checks informed octave conventions for piano and concert harp, a clarinet key center and kalimba tuning. Selected medium strikes for three very quiet high marimba notes. Playback adjustments are separate from the recordings. All 20 browser patches triggered and released in Chromium. Verified every pitch and velocity has one region per instrument and every ZIP contains the expected WAV hashes. See [playback and restoration](../../SAMPLE_LIBRARY.md#play-the-acoustic-collection).

**Pending** — listening preferences, Mac, physical MIDI response and external sampler playback. Recheck upstream terms and hashes before changing releases.

## Start here

**2026-11-04 update:** user says the keyboard-test notes sound okay; physical playing
remains pending. Added [operating instructions](../../SAMPLE_LIBRARY.md) and a
verify/restore command using tracked receipts. Earlier audition-pending statements
below describe the original 2026-11-03 test.

- [Local sound browser](../../../engine/studio-shared/sample-library/free-starter/index.html):
  78 playable previews, searchable by name/BPM, with source and sound-type filters.
  Open this HTML file in a web browser. Audio and previews are local; external source
  links are optional. MP3 previews are peak-matched; original files are untouched.
- [Free Sounds - Starter Tour.mp3](../../../review/Free%20Sounds%20-%20Starter%20Tour.mp3):
  66-second sampler, three examples from each of nine downloaded sources.
- [Keyboard Test - Tujhe Piano.mp3](../../../review/Keyboard%20Test%20-%20Tujhe%20Piano.mp3):
  23-second test: reference sound, 25 ascending notes, melody at 15.25s, chords at 21.07s.
- [All downloaded selections](../../../engine/studio-shared/sample-library/free-starter/).
- [25 piano notes: WAV, SFZ and individual MP3s](../../../engine/studio-shared/instruments/tujhe-piano-keyboard-test/).

**Result:** 53 external audio files from **nine sources**, plus 25 song-derived notes.
No accounts created, email addresses submitted, paid subscriptions, installers or
new instrument players used. Larger source archives remain alongside the selected
files. Most downloaded sets here are a few example samples; the FreePats xylophone
is a complete mapped SFZ instrument with all referenced samples.

## Direct downloads that worked

Every row was received, reviewed and locally tested on 2026-11-03. `tested` means
downloaded and decoded audio, not a listening-quality endorsement or DAW compatibility
test. The source column is the exact discovery URL; exact asset URLs, byte sizes,
SHA-256 hashes and archive member paths are in the receipts linked below.

| Source | Useful material / filtering | Local test result | Decision / next action |
| --- | --- | --- | --- |
| [SampleRadar](https://www.musicradar.com/news/tech/free-music-samples-royalty-free-loops-hits-and-multis-to-download-sampleradar) | Large genre/themed pack index; limited per-sample filtering. Files often carry BPM. | `tested`: [hardware drum machines pack](https://www.musicradar.com/music-tech/samples/sampleradar-493-free-hardware-drum-machine-samples), 3 beat loops (95/120/130 BPM), kick, snare and hat extracted. ZIP 252,193,632 bytes; 494 audio entries counted. | `adopted` starter source for beats/drums. Publisher permits music use, excludes standalone sample redistribution. |
| [Sampletopia](https://www.sampletopia.org/) | Pack/blog browsing, original drums and characterful samples; modest filtering. | `tested`: [Dope Drums Vol 6](https://www.sampletopia.org/2024/07/dope-drums-vol-6-sample-pack.html), 5 selected hits from a 128-WAV archive; direct Gofile ZIP worked. | `adopted` starter source. Creator describes Dope Drums as original and royalty-free; other collections on the site have different provenance, so keep pack identity. |
| [Producer Space](https://producerspace.com/) | Vocal shouts, mouth percussion, computer voices; browsable named packs with previews. | `tested`: 6 WAVs + license via individual files in [Internet Archive collection](https://archive.org/details/producer-space-cc0-sample-library). One additional Ah download timed out. | `adopted` starter source for voices/FX; published CC0. Avoid downloading the whole library merely to audition a few sounds. |
| [FreePats](https://freepats.zenvoid.org/) | Instruments grouped by family; format/size/version tables. | `tested`: [xylophone](https://freepats.zenvoid.org/ChromaticPercussion/xylophone.html), complete 2020-07-06 SFZ pack, 18 WAVs plus mapping/license. | `adopted` ready instrument candidate; CC0. Soft/loud layers mapped in the supplied SFZ; player integration still untested. |
| [SFZ Instruments](https://sfzinstruments.github.io/) / [Weresax](https://github.com/sfzinstruments/karoryfer.weresax) | Instrument-family directory; GitHub folders expose individual samples. | `tested`: 3 alto-sax A3 recordings (soft/loud and alternate take), README/license. Tree `a4d756b21d2a573aca0d840cce7e71ba5effd4c6`. | `adopted` samples for audition; complete Weresax instrument was **not** downloaded. CC0 license retained. |
| [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) | Orchestra folders by instrument, articulation and note. | `tested`: flute, marimba and solo violin WAVs plus license/README. Tree `440300901dfe9275fd84e0b7763af1f8443ae62e`. | `adopted` starter orchestral samples; CC0. Three excerpts, not a complete playable orchestra installation. |
| [University of Iowa](https://theremin.music.uiowa.edu/MIS.html) | Instrument, articulation, dynamics, register; practical tables rather than modern search. | `tested`: [flute page](https://theremin.music.uiowa.edu/MISflute.html), 3 AIFFs, including register runs and a high note. | `candidate`: useful raw instrument recordings; requires trimming/mapping. Page describes recordings as freely available; no separate standardized license was captured. |
| [Philharmonia](https://philharmonia.co.uk/resources/sound-samples/) | Orchestral-family ZIP downloads; descriptive instrument/articulation filenames. | `tested`: percussion archive (148 MP3s), 6 selected bells/shaker/drum/tambourine/triangle clips. | `adopted` audition source. These source files are MP3, not lossless WAV. Site permits music use and excludes redistribution as standalone samples/instruments. |
| [KB6](https://samples.kb6.de/) / [download list](https://samples.kb6.de/downloads.php) | Vintage drum-machine list by make/model; no BPM/key search. | `tested`: Linn AdrenaLinn1 RAR; kick, hat and percussion extracted with existing Windows 7-Zip 19.00, decoded successfully. | `candidate`: useful drum-machine sounds; archive had no captured per-pack license. Retain provenance and review pack terms before adopting beyond audition. |

Best immediate fit: **SampleRadar + Sampletopia for beats, FreePats/SFZ Instruments
for keyboard instruments, Producer Space for unusual voices and accents.** Our local
browser supplies consistent searching across this small downloaded selection.

## Strong search, but an account or delivery step

All URLs below were received/reviewed on 2026-11-03; no account/download completed.

| Exact source | Discovery / access evidence | State and next action |
| --- | --- | --- |
| [Freesound search](https://freesound.org/search/) and [FAQ](https://freesound.org/help/faq/) | Search, tags and license filters; FAQ explicitly requires login for original downloads. Excellent for field recordings/foley. | `deferred`: free account required; not downloaded. |
| [Looperman loops](https://www.looperman.com/loops) and [FAQ](https://www.looperman.com/help/faq/loops) | Musical loops with genre/instrument/BPM/key browsing; FAQ explicitly requires account/login. | `deferred`: strong candidate if user later wants a free account; not a subscription requirement. |
| [Sample Focus FAQ](https://api.samplefocus.com/about) and [credits explanation](https://samplefocus.com/blog/introducing-download-credits/) | Sample discovery with credits; old replenishment figures should not be treated as current account entitlement. | `deferred`: free-tier/account/quota model; no account or download. |
| [Pianobook packs](https://www.pianobook.co.uk/packs/) and [example login gate](https://www.pianobook.co.uk/members/login/?redirect_url=https%3A%2F%2Fwww.pianobook.co.uk%2Fpacks%2Fhome-piano%2F) | Instrument and sampler-format discovery; sampled instruments rather than just raw loops. | `deferred`: example download route requires login; individual external creator links may differ. |
| [99Sounds drums](https://99sounds.org/drum-samples/) → [Gumroad pack](https://99sounds.gumroad.com/l/99s013) | Curated themed packs, search/category browsing; supplied download leads to Gumroad. Direct site request returned HTTP 406; web-readable page reviewed. | `deferred`: checkout/delivery route not completed; no email submitted. |
| [Wavparty](https://wavparty.com/) / [ER-1 pack](https://wavparty.com/downloads/er-1-sample-pack/) → [Gumroad](https://wavparty.gumroad.com/l/er-1-sample-pack) | Hardware-specific drums and synths; pack pages and demos, no unified musical filters. | `deferred`: free pack routes to Gumroad, not direct audio. Checkout not completed. |
| [Samples From Mars free collection](https://samplesfrommars.com/collections/free) | Hardware/pack categories, free alongside paid products. | `candidate`: reviewed catalog only; store checkout/download not tested. |
| [Cymatics vault](https://cymatics.fm/pages/free-download-vault) | Themed freebies/presets; reviewed page labels packs LOCKED / UNLOCK FOR FREE. | `deferred`: unlock flow not completed; not treated as an anonymous direct source. |

## Other sources checked

| Exact source | Evidence / local test | State and next action |
| --- | --- | --- |
| [Kenney Audio](https://kenney.nl/assets/category:Audio) / [Sci-fi Sounds](https://kenney.nl/assets/sci-fi-sounds) | Audio category, tags and search; CC0 game/FX sounds. The normal anonymous download-link endpoint returned HTTP 403. | `candidate`: retry ordinary browser download later; no file obtained. |
| [Legowelt](https://legowelt.org/samples/) | Artist's synthesizer/drum packs; browser-find by hardware name. Page permits use in productions, but current links use WeTransfer; shell page fetch returned HTTP 466. | `candidate`: no successful download; old direct-link claims not relied on. |
| [Transmission Samples](https://www.transmissionsamples.com/free-downloads) | Genre sample/MIDI demos. Page says free demos do not include the paid-pack license, despite broader promotional wording elsewhere. | `deferred`: not a preferred unrestricted free-library source; not downloaded. |
| [Bedroom Producers Blog](https://bedroomproducersblog.com/free-download/) | Free-release discovery index, including its own packs; access depends on linked creator. | `reviewed`: useful discovery feed, no download in this task. |
| [OpenGameArt search](https://opengameart.org/art-search?keys=drum) | Candidate game-audio/music directory; web request failed. | `candidate`: access/filter/download unverified in this session. |

## Reddit communities and actual pack attempts

Received/reviewed 2026-11-03. Public community pages were read without signing in;
Reddit discovery is not proof of a pack's origin, licensing or download reliability.

| Exact source | Use / evidence | State / local result |
| --- | --- | --- |
| https://www.reddit.com/r/FreeSounds/ | Instruments, soundbanks and free-release announcements; subreddit search and sorting. | `reviewed`: promising discovery community. |
| https://www.reddit.com/r/Drumkits/ | Drum/one-shot packs; creator releases mixed with collections and posts explicitly labelled leaks. | `reviewed`: prefer attributable creator posts; no leaked-pack download selected. |
| https://www.reddit.com/r/samplesforall/ | Sample/loop sharing and requests; mixed quality and access friction. | `reviewed`: creator-linked pack attempted below. |
| https://www.reddit.com/r/Samplehunters/ | Identifying samples in songs and finding source material. | `reviewed`: more useful for favorite-song research than a filtered pack catalog. |
| https://www.reddit.com/r/FreeSounds/comments/15o9296 | Sampletopia creator's Dope Drums announcement, explains original sound creation and no signup. | `reviewed` lead; downloaded current Vol 6 from the creator site successfully. |
| https://www.reddit.com/r/samplesforall/comments/1f8r5gd/this_sub_is_a_mess_let_me_try_to_change_that/ | Lentikula's claimed CC0 drums, granular ukulele, pads and synth loops. | `tested` access only: linked https://drive.google.com/file/d/1nIdhNl78msHFiguGwfQy7HMHF551T9HS/view opened; download endpoint returned HTML rather than ZIP. No audio downloaded; `deferred`. |

No subscription source is needed. Splice is excluded by the user's stated preference.

## Song-to-keyboard test

Source: **Tujhe Dekha Toh (Piano Instrumental)**,
https://www.youtube.com/watch?v=005od2S9Lj4 — original URL received earlier; reused
2026-11-03. Existing MP3-derived normalized WAV, source ID
`Tujhe_Dekha_Toh__Piano_Instrumental___005od2S9Lj4__6a0c2783`.
Full source and previous remix evidence: [earlier card](instrumental-dialogue-remix.md).

- Arbitrarily selected song, then chose a pitch-stable piano-like chop at **2.195–2.494s**.
- pYIN estimated MIDI 52.14996; corrected about **−15 cents** to E3 (MIDI 52).
- Existing `studio_core.multisample` produced **25 WAVs**, MIDI **40–64**. Filenames
  use scientific octave naming; Ableton may display different octave numbers.
- **25 individual MP3s** in `mp3-notes/`; use the WAVs and SFZ for actual playing.
- This is the same short recording pitched across the keyboard, with a small fade
  and mono downmix. It is not a sustained, multi-velocity acoustic piano model.
- Five pitch spot checks across the range were within 1 cent by the same pYIN
  estimator. This is a consistency check, not an independent listening judgment.
- 23.369s demo: two reference hits, all 25 notes, a new minor melody, then chords.
  WAV peak 0.44519; decoded MP3 peak 0.44489; finite/non-clipping.
- Status: `tested` audio generation, user audition pending. No DAW or physical
  keyboard import has been verified for this new kit.

Reproduce from `engine/` using a fresh name (existing kits are preserved):

```sh
.venv/bin/python scripts/build_sample_keyboard_demo.py \
  --source studio-shared/audio/Tujhe_Dekha_Toh__Piano_Instrumental___005od2S9Lj4__6a0c2783.wav \
  --source-id Tujhe_Dekha_Toh__Piano_Instrumental___005od2S9Lj4__6a0c2783 \
  --start 2.195 --end 2.494 --name another-piano-test
```

Agent runs commands; user does not need to. Source WAV SHA-256, package versions,
script hashes and note-by-note receipts are in the [keyboard verification](../data/keyboard-test-2026-11-03.json).
The exact render-time script is preserved inside the local kit; later formatting
of the repo script did not change DSP behavior.

## Evidence and verification

- [Download receipts](../data/free-sounds-2026-11-03-downloads.json): exact URLs,
  results, source tree hashes, file sizes and SHA-256. Failed requests retained.
- [Extracted archive members](../data/free-sounds-2026-11-03-extraction.json).
- [Audio catalog and hashes](../data/free-sounds-2026-11-03-catalog.json).
- [Tour cue sheet](../data/free-sounds-2026-11-03-tour-cues.json) and
  [verification](../data/free-sounds-2026-11-03-verification.json).
- Every selected audio file decoded; all 78 preview MP3s decoded and checked for
  finite values/clipping. Starter tour decoded peak **0.59619**.
- 158 local HTML links resolve; all 78 source-audio hashes verified. Live UI testing
  was blocked by the browser tool's `sandboxCwd is not a local file URI` error.
  Filtering UI is supplied but not claimed interactively tested.
- Ruff checks passed for both added scripts. No core DSP changes; no full engine
  test run needed for these audition/export scripts.
- `build_sample_library_review.py` rebuilds the local catalog, previews and tour
  from the saved receipts, without networking. Only generated outputs are replaced.
- Review MP3s were copied atomically after verification; previous remixes remain intact.

Next: audition the two review files, pick favorite sound families, then expand those
sources selectively. The current starter selection is deliberately small even where
a downloaded archive contains many more sounds.
