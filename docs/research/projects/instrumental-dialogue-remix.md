# Instrumental and dialogue remix

Received 2026-10-24. User requests source 1 as the existing instrumental, source 2 voice only, singing starting at instrumental timeline 37.0s. Speed up the voice to fit the instrumental's pace with pitch preserved. Use the recipe renderer and repo-root review.

| Exact source URL | Date received | Intended use | Verification | Local test | Decision / next action |
| --- | --- | --- | --- | --- | --- |
| https://www.youtube.com/watch?v=005od2S9Lj4 | 2026-10-24 | Full instrumental backing | reviewed; yt-dlp confirms Tujhe Dekha Toh (Piano Instrumental), uploader InsTrumentaL & RemiX LoverS | tested; downloaded/ingested 285.001723s, stereo 44.1kHz | adopted as full-length backing; no separation needed |
| https://www.youtube.com/watch?v=UJmbn1sQw2A | 2026-10-24 | Voice only, sped up to backing pace | reviewed; yt-dlp confirms Peter, Paul and Mary, 500 Miles (2004 Remaster) | tested; downloaded/ingested 167.810612s, vocal separation completed | adopted for voice only; trim first entrance and match piano beat grid |


## Local preparation

Source IDs: `Tujhe_Dekha_Toh__Piano_Instrumental___005od2S9Lj4__6a0c2783` and `500_Miles__2004_Remaster___UJmbn1sQw2A__62c00108`. Downloaded through the existing studio fetch wrapper, yt-dlp 2026.07.04, FFmpeg 6.1.1; separation/analyze skipped during fetch to preserve the already instrumental backing.

The voice-only track uses the previously tested cached `vocals_mel_band_roformer.ckpt`, SHA256 `87201f4d31afb5bc79993230fc49446918425574db48c01c405e44f365c7559e`, via audio-separator 0.30.2/PyTorch 2.12.1+cu130/CUDA RTX 5070. GPU extraction finished in ~19s after model loading. Full-duration `mel_roformer_vocals` and `mel_roformer_other` registered in the 500 Miles manifest; only vocals used in the mix. Same model source/reference evidence as the DtMF card, no new model download or dependency installation.

Full-track analyzer estimates piano 97.5 BPM/E minor (0.645 confidence), 500 Miles 95.7 BPM/D major (0.494); those are estimates. A finer 256-hop beat analysis at 22.05kHz gives piano ~96.6–96.7 BPM by elapsed local beat spans and the source ~94.2–94.4. Every sixteen beats maps to corresponding piano beats. The protected requested timeline start is 37.0s; vocal energy onset is around source 19.88s, after the source's instrumental opening. Source vocal end retained to 163.25s including its decaying tail. Mean acceleration 2.528%, local intervals about 0–5.45%, pitch ratio 1.0. Numeric key disagreement does not automatically authorize transposition; no pitch shift applied.

Recipe `engine/recipes/tujhe-dekha-toh-500-miles.json`. Original piano duration/timing retained, with -9dB gain and short boundary fades. Vocal uses a 65Hz high-pass, otherwise original tone, 10ms entrance fade and 0.85s tail fade. Only two editing tracks. The vocal ends around 176.835s; the remaining original piano continues through 285.002s. No vocal repetitions or added material. Beat/timing evidence saved in the song package's beat-analysis.json and timing-analysis.json. Musical alignment and separation quality remain for user audition.

## Verified delivery

State `tested`, `adopted` as the first listening draft; subjective blend still awaits user audition. Full 4:45.002 piano retained; two stereo PCM24 editing tracks, lossless mix.wav and 320kbps MP3 saved at `engine/studio-shared/remixes/tujhe-dekha-toh-500-miles/renders/666cc15f5f4ebc85/`. Stable review file: `review/Tujhe Dekha Toh x 500 Miles.mp3`.

- Vocal track is exactly silent before 37.0s; first 10ms window above RMS .003 is at 37.01s.
- Piano interior differs from original times -9dB gain by at most 1.191e-7 (PCM24 quantization); no timing change.
- Finite output, no clipping: WAV peak 0.819468, decoded MP3 peak 0.822766; editing-track sum residual 0.0; MP3 padding zero. Vocal/piano RMS during 40–170s are 0.07517 / 0.07794.
- Render fingerprint `666cc15f5f4ebc85574aa58adc9d96022be096dc06c63156ecdc224f33ade049`; preview SHA256 `c5402396fa27cec257f2cb60bc806e67fa9570e316ac1136de7b13d44feb67d0`. Source normalized WAV hashes and placement verification stored in placement-check.json; all input/output hashes in verification.json. Recipe validation and idempotent publication passed; no engine code changed.
