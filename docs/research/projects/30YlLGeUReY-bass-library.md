# Song stems and bass sample candidates

Received **2026-11-07**: https://www.youtube.com/watch?v=30YlLGeUReY

- State: `tested`; full song downloaded, ingested, separated and exported locally.
- Intended use: user loves the hook bass and wants a library of similar playable
  sounds. Retain original audio and aligned stems, then harvest bass candidates.
- Verification: downloader metadata identifies **Bad Bunny - DAKITI (Letra) ft.
  Jhayco**, source ID `Bad_Bunny_-_DAKITI__Letra__ft__Jhayco__30YlLGeUReY__c485f4fc`.
- Local result: six aligned stereo WAV stems at 44.1 kHz, 9,044,992 frames
  (205.101859s): bass, drums, other, vocals, plus a Kim split of other into
  other_instrumental/backing_vocals. Fine stems are alternatives to other, not
  extra independent layers; labels are model estimates, not guaranteed isolation.
- Harvest: 16 automatic bass onset candidates (0.07–1.0 seconds), ranked by peak.
  These are not 16 distinct instruments or confirmed hook slices. Timestamps are
  preserved in the manifest/receipt. Audition and refine boundaries/fades before
  building a pad kit; pitch mapping and looping have not been applied.
- Export: `engine/studio-shared/exports/Bad_Bunny_-_DAKITI__Letra__ft__Jhayco__30YlLGeUReY__c485f4fc/`.
  `stems/` has simple filenames; `oneshots/bass/` has the candidate slices.
- Listening: `review/DAKITI - Bass.mp3` and `review/DAKITI - Other Instruments.mp3`,
  full-length and reduced 3 dB for encoder headroom. Decoded peaks 0.525844 and
  0.637473 respectively; original WAV stem levels preserved.
- Analysis estimate: 110.0 BPM, E minor (confidence 0.752); no musical validation.
- Verification: all 23 WAV assets finite, all six stems match source frame count;
  export copies match their source hashes. No stem has full-scale samples.
  Normalized source PCM16 reaches full scale (13,331 channel samples at or beyond
  32767/32768); do not claim pristine source fidelity or restored lossless audio.
- Environment: sandbox doctor could not access CUDA; outside sandbox PyTorch
  2.12.1+cu130 detected RTX 5070. audio-separator 0.30.2 used cached
  `htdemucs_ft.yaml` (four checkpoint ensemble) and `Kim_Vocal_2.onnx`.
- Exact source/output/model SHA-256 values, versions and slice timestamps:
  [verification receipt](../data/dakiti-stems-2026-11-07.json).
- Follow-up **2026-11-07**: user asked to inspect all stems and find the bass without
  requiring a timestamp. Compared all six stems, rather than treating a timestamp
  response as a prerequisite. Opening 0–35s bass-stem 30–250 Hz RMS is 0.13221,
  versus drums 0.01173, other 0.00225 and vocals 0.01506. This identifies the bass
  stem as the dominant opening low-frequency layer; it does not confirm chorus
  boundaries by listening. Whole-song drum low-frequency energy is higher because
  that measurement also includes the kick; do not use total energy as an instrument label.
- Extracted the unfiltered bass opening **0–35s**, 15ms boundary fades, as a PCM24
  WAV section, registered in the manifest and copied to export `sections/bass_focus/`.
  Listening copy: `review/DAKITI - Bass Focus.mp3`, -3 dB encoder headroom,
  decoded peak 0.373445, duration 35s. [Comparison and output hashes](../data/dakiti-bass-focus-2026-11-07.json).
- Next action: audition/refine useful bass notes from this passage for a playable
  bank. No claim of auditory review is made from numeric checks. Preserve all full
  stems; audio remains local/ignored by Git. No further timestamp clarification is required.
