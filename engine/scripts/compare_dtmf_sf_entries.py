"""Render two alternate first entrances for listening against smooth revision 3."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from build_dtmf_san_francisco_layered import OUT, SR, process, write_wav

BASE = OUT / '05_smooth_fades'
DEST = OUT / '07_entry_balance_comparison'
REVIEW = Path(__file__).resolve().parents[2] / 'review'


def build():
    if (DEST / 'verification.json').exists():
        print(f'Existing comparisons preserved: {DEST}')
        return
    meta = json.loads((BASE / 'arrangement.json').read_text())
    a = round(meta['drop_project_seconds'] * SR)
    b = round(meta['hook_first_delivery_project_seconds'] * SR)
    tracks = {p.name: sf.read(p, dtype='float32', always_2d=True)[0]
              for p in sorted((BASE / 'tracks').glob('*.wav'))}
    raw = {p.name: sf.read(p, dtype='float32', always_2d=True)[0]
           for p in (OUT / '04_layered_revision/tracks').glob('*San_Francisco*.wav')}
    # Locate a clearly audible first syllable using 10ms RMS windows, prior to
    # the extra long fades. This is an energy estimate, not a lyric timestamp.
    voice = raw['05_San_Francisco_clear_vocals.wav']
    hop = round(.01 * SR)
    levels = np.array([np.sqrt(np.mean(voice[i:i+hop] ** 2))
                       for i in range(a, a + 2 * SR, hop)])
    onset = int(np.flatnonzero(levels > .15 * levels.max())[0]) * hop
    results = {}
    for label, shift in [('A - Earlier fade', round(60 / meta['dtmf_beat_bpm'] * SR)),
                         ('B - Words on beat', onset)]:
        folder = DEST / label
        (folder / 'tracks').mkdir(parents=True, exist_ok=True)
        rendered = []
        for name, original in tracks.items():
            audio = original.copy()
            if 'San_Francisco' in name:
                vocal = 'vocals' in name
                level_db = 1.5 if vocal else -2.0
                first_in = (.45 if vocal else 1.0) if label.startswith('A') else (.12 if vocal else .35)
                fade_out = 1.10 if vocal else 1.50
                second_in = .55 if vocal else 1.0
                second_a = round(meta['sf_next_lines_project_seconds' if vocal
                                      else 'hook_repeat_project_seconds'] * SR)
                second_b = round(meta['sf_next_lines_end_project_seconds'] * SR)
                for start, end, advance, fade_in in [(a, b, shift, first_in),
                                                     (second_a, second_b, 0, second_in)]:
                    clip = raw[name][start:end].copy()
                    clip = process(clip, f'afade=t=in:d={fade_in}:curve=hsin,'
                                   f'afade=t=out:st={len(clip)/SR-fade_out}:d={fade_out}:curve=hsin,'
                                   f'volume={level_db}dB')
                    audio[start:end] = 0
                    audio[start-advance:end-advance] = clip
            else:
                assert np.array_equal(audio, original)
            path = folder / 'tracks' / name
            write_wav(path, audio)
            rendered.append(sf.read(path, always_2d=True)[0])
        mix = sum(rendered)
        assert np.isfinite(mix).all() and np.max(np.abs(mix)) < 1
        wav = folder / 'mix.wav'
        mp3 = folder / 'mix.mp3'
        write_wav(wav, mix)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(wav),
                        '-codec:a', 'libmp3lame', '-q:a', '2', str(mp3)], check=True)
        decoded = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(mp3),
                                  '-f', 'f32le', 'pipe:1'], capture_output=True, check=True)
        peak = float(np.max(np.abs(np.frombuffer(decoded.stdout, dtype='<f4'))))
        assert peak < 1
        destination = REVIEW / f'DtMF x San Francisco - {label}.mp3'
        shutil.copyfile(mp3, destination)
        assert mp3.read_bytes() == destination.read_bytes()
        results[label] = {'first_sf_section_advance_seconds': shift / SR,
                          'first_sf_clip_start_seconds': (a-shift)/SR,
                          'beat_start_seconds': a/SR, 'duration_seconds': len(mix)/SR,
                          'wav_peak': float(np.max(np.abs(mix))), 'mp3_peak': peak,
                          'dtmf_unchanged': True, 'second_sf_section_timing_unchanged': True,
                          'sf_vocal_change_db': 1.5, 'sf_instruments_change_db': -2.0,
                          'first_fade_in_vocal_instruments_seconds': [.45, 1.0] if label.startswith('A') else [.12, .35],
                          'second_fade_in_vocal_instruments_seconds': [.55, 1.0],
                          'fade_out_vocal_instruments_seconds': [1.10, 1.50],
                          'preview_sha256': hashlib.sha256(mp3.read_bytes()).hexdigest()}
        (folder / 'arrangement.json').write_text(json.dumps(results[label], indent=2)+'\n')
    results['measured_raw_first_vocal_onset_after_clip_start_seconds'] = onset/SR
    (DEST / 'verification.json').write_text(json.dumps(results, indent=2)+'\n')
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    build()
