# Ableton and playable song samples

Received/reviewed: **2026-11-03**. User is considering MiniLab 3 + bundled Live Lite,
asks about Standard value/sales, free instruments/community tools, and mapping a
song sound across keyboard notes. Discussion only; no purchases or installs authorized.

## Decision

Latest preference, 2026-11-03: **no paid subscriptions for samples**. User authorized
anonymous free-sample downloads and a song-derived keyboard test; completed results
and access checks are in [free-sample-sources.md](free-sample-sources.md). Splice is
now rejected for this workflow, rather than a possible next purchase.

User clarification, 2026-11-03: physical keyboard is desired; prioritize finding
actual sampled instruments, beats and unusual sounds easily, alongside harvesting
favorite songs. A list of sample players does not answer that need. MiniLab remains
the preferred candidate; no $300–400 DAW purchase decision has been made.

Candidate: try Windows Live with our existing WAVs and a sampled instrument before
buying Standard. Lite's eight tracks can demonstrate the workflow; the seven-track
DtMF render plus one sampled instrument fits exactly. Standard becomes useful when
independent stems, accents and instruments exceed that limit. Register bundled Lite
before checking personalized upgrade pricing. A 2026 Black Friday offer is unconfirmed.

## Reference ledger

All sources below were discovered and reviewed on 2026-11-03 for this request.
Verification is vendor documentation, not local installation/testing. No downloaded
software version, binary hash or new audio test exists for these candidates.

| Exact source | Claim / intended use | Verification / state | Local test / next action |
| --- | --- | --- | --- |
| https://support.arturia.com/hc/en-us/articles/6194021031708-MiniLab-3-Software-Bundle | MiniLab includes Live Lite, Analog Lab Intro; current registrations include Komplete Select | reviewed, vendor FAQ | Not tested; confirm actual registered bundle before purchase decisions |
| https://www.arturia.com/products/hybrid-synths/minilab-3/overview | Controller specifications / compact keyboard | reviewed, candidate | Not tested on hardware; audition key size/feel |
| https://www.ableton.com/en/products/live-lite/ | Lite license does not expire | reviewed | No local Live session verified |
| https://www.ableton.com/en/upgrade-live/ | Lite 8 tracks, Intro 16, Standard/Suite unlimited; feature comparison | reviewed | Candidate Lite test with existing stems; extracted feature checkmark cells are blank, do not infer every inclusion from text extraction |
| https://www.ableton.com/en/products/live-lite/what-is-live-lite/ | Arrangement/Session workflows, audio and MIDI recording | reviewed | Test sample performance and recording locally next |
| https://www.ableton.com/en/blog/ableton-live-12-3-coming-nov-25/ | Historical 25% Live/Packs sale through December 2, 2025 | reviewed, historical evidence | No 2026 Black Friday promotion confirmed; recheck before purchase |
| https://www.ableton.com/en/press/ | November 2025 and April 2026 sale announcements | reviewed | Historical evidence only, no promised future price |
| https://www.ableton.com/en/shop/live/ | Current edition/upgrade shopping | reviewed | Browser returned regional DKK/EUR prices; USD checkout not verified |
| https://help.ableton.com/hc/en-us/articles/209772965-Buying-Live-FAQ | Personalized upgrade prices require account login | reviewed | Register Lite and compare upgrade offer when user ready |
| https://www.ableton.com/en/trial/ | 30-day Live trial | reviewed (search returned same route with ?trk=public_post-text) | Not installed; candidate no-purchase evaluation |
| https://www.ableton.com/en/live-manual/12/live-instrument-reference/#simpler | Sample playback, pitch, envelopes and looping | reviewed | Test one clean tuned chop in Simpler; no native Live preset verified |
| https://www.ableton.com/en/live/compare-editions/ | Max for Live included with Suite, not Standard as purchased | reviewed | Community Max devices are not automatically usable with Lite/Standard |
| https://www.plogue.com/products/sforzando.html | Free SFZ player for existing exported kits | reviewed, candidate | Not locally verified; load our SFZ next if choosing this route |
| https://www.decentsamples.com/product/decent-sampler-plugin/ | Free sample-library player | reviewed, candidate | Not locally verified; our SFZ is not a Decent Sampler preset |
| https://www.pianobook.co.uk/about/ | Community instruments, free Decent Sampler ecosystem | reviewed, candidate | Select compatible library format; individual downloads not tested |
| https://vital.audio/ | Basic free tier includes full synth; fewer bundled presets | reviewed, candidate | Not installed/tested; complementary synth rather than replica of sampled acoustic instrument |
| https://www.tracktion.com/products/waveform-free | Free DAW, unlimited tracks and third-party plugins | reviewed, candidate | Not installed/tested; alternative if Live UI or track limit is unsuitable |

## Sound-library follow-up — 2026-11-03

All sources received/reviewed on this date; no new downloads, installations or local
tests. These are candidates, not adopted dependencies.

| Exact source | Intended use / verification | State / next action |
| --- | --- | --- |
| https://www.pianobook.co.uk/packs/ | Actual community sampled-instrument libraries; catalog reviewed | candidate; curate a small compatible shortlist |
| https://www.musicradar.com/news/tech/free-music-samples-royalty-free-loops-hits-and-multis-to-download-sampleradar | Publisher's free WAV packs: beats, hits, loops, multisamples and found sounds; reviewed | candidate; select percussion and textures, retain pack terms |
| https://www.native-instruments.com/products/komplete-select-band | Select offers Band, Beats and Electronic editions; vendor reviewed | candidate; inspect Arturia redemption choice before choosing |
| https://splice.com/sounds | Paid sample discovery, individual previews and genre/instrument/key/BPM search; vendor reviewed | deferred; optional convenience if free curated packs are insufficient |
| https://support.splice.com/en/articles/8652594-finding-sounds | Search/filter workflow; vendor reviewed | reviewed; no local test |
| https://help.bandlab.com/hc/en-us/articles/360018942593-BandLab-Sounds | Sample library candidate; vendor reviewed | deferred; do not describe entire catalog as free |
| https://blog.bandlab.com/bandlab-membership/ | Membership expands Sounds access; vendor reviewed | deferred; account-specific free access untested |

Proposed library workflow (not yet built as a unified browser): curated instrument
presets, drum/loop WAV packs, and favorite-song chops with source timestamps, pitch,
BPM and audition clips. Existing harvest/multisample code supplies preparation;
tagging, audition and reliable DAW preset handoff still need a practical trial.
Prefer a small useful collection over bulk downloads. Start with bundled Live Lite;
evaluate paid Standard only after a concrete track-count/editing limitation appears.

## Repo evidence and gaps

Inspected `engine/src/studio_core/multisample.py` and `engine/tests/test_multisample.py`.
Existing code estimates a monophonic root with pYIN (or accepts an explicit root),
pitch-shifts via librosa, writes one WAV per semitone and an SFZ key map. Existing
tests cover synthetic-tone pitch detection and output existence; not realistic tone
quality or Live integration. No tests rerun for this documentation-only discussion.

This is transposing one recording, not reconstructing how the original instrument
would actually sound at every pitch. Current builder downmixes to mono, rounds the
root to a semitone, and provides no sustain-loop, velocity-layer, articulation or
round-robin mapping. Chords/mixed sources and wide shifts need audition. The module's
suggestion that the optional neural timbre path supplies a true multisampled instrument
is unverified and should not be treated as an implemented capability.

Next proof: choose a clean single note from an existing stem; retain WAV source;
check tuning/cents, trim/fade, map a modest range, set envelope/loop where useful,
record a new MIDI melody over the remix and audition. A separate chop/pad bank can
trigger different phrases. Neither needs AI song generation. Windows Live remains
the audio host while WSL prepares files; native project creation/control is unverified.

Earlier `keyboard-instrument-sounds.md` is historical: its generation-first optional
ideas and implication of direct SFZ loading in Ableton Sampler are not prerequisites.
Use an SFZ-capable plugin for our SFZ export, or the original WAV in Simpler.
