"""Rebuild the selected A mix from fresh vocals, faster phrasing and intro chops."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from align_saun_tupac import warp
from build_dtmf_san_francisco import BEAT, OUT, SF, SR, crop, place
from build_dtmf_san_francisco_layered import process, write_wav
from studio_core.library import add_asset, load_manifest, resolve_asset_path, resolve_audio
from studio_core.models import AssetKind

DEST = OUT / '08_natural_faster'
PARENT = OUT / '07_entry_balance_comparison/A - Earlier fade'
REVIEW = Path(__file__).resolve().parents[2] / 'review'
MODEL = 'vocals_mel_band_roformer.ckpt'
SPEED = 1.03


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rms(audio):
    return float(np.sqrt(np.mean(np.square(audio.astype('float64')))))


def smooth(audio, entry, exit):
    return process(audio, f'afade=t=in:d={entry}:curve=hsin,'
                   f'afade=t=out:st={len(audio)/SR-exit}:d={exit}:curve=hsin')


def render(source, anchors):
    start, end = anchors[0][0], anchors[-1][0]
    mapping = np.rint([((s-start)*SR, t*SR/SPEED) for s, t in anchors]).astype('uint32')
    return warp(crop(source, start, end), SR, mapping)


def build(force=False):
    if (DEST / 'verification.json').exists() and not force:
        print(f'Existing revision preserved: {DEST}')
        return
    (DEST / 'tracks').mkdir(parents=True, exist_ok=True)
    meta = json.loads((OUT / '04_layered_revision/arrangement.json').read_text())
    a_meta = json.loads((PARENT / 'arrangement.json').read_text())
    frames = round(meta['duration_seconds'] * SR)
    manifest = load_manifest(SF)
    model_path = Path('/tmp/audio-separator-models') / MODEL
    model_hash = digest(model_path)
    sources = {}
    for label in ('vocals', 'other'):
        files = list((Path('studio-shared/stems') / SF / 'mel_roformer_full').glob(f'*_({label})_*.wav'))
        assert len(files) == 1
        path = files[0]
        audio, rate = sf.read(path, dtype='float32', always_2d=True)
        assert rate == SR and len(audio) == sf.info(resolve_audio(SF)).frames
        assert np.isfinite(audio).all()
        sources[label] = audio
        if not any(resolve_asset_path(a.path).resolve() == path.resolve() for a in manifest.assets):
            manifest = add_asset(manifest, AssetKind.STEM, path,
                                 meta={'stem': f'mel_roformer_{label}', 'pass': 'mel_roformer_full',
                                       'model': MODEL, 'model_sha256': model_hash})
    tracks = {}
    for path in sorted((PARENT / 'tracks').glob('*DtMF*.wav')):
        tracks[path.stem] = sf.read(path, dtype='float32', always_2d=True)[0]
    old_voice = sf.read(PARENT / 'tracks/05_San_Francisco_clear_vocals.wav', dtype='float32')[0]
    old_music = sum(sf.read(PARENT / 'tracks' / name, dtype='float32')[0]
                    for name in ('06_San_Francisco_guitar.wav', '07_San_Francisco_percussion.wav'))
    voice = np.zeros((frames, 2), dtype='float32')
    music = np.zeros_like(voice)
    edits = []
    for index, (anchors, target, old_end) in enumerate([
        (meta['sf_first_verse_anchors_source_relative_target'],
         a_meta['first_sf_clip_start_seconds'],
         meta['hook_first_delivery_project_seconds'] - a_meta['first_sf_section_advance_seconds']),
        (meta['sf_next_lines_anchors_source_relative_target'], meta['sf_next_lines_project_seconds'],
         meta['sf_next_lines_end_project_seconds']),
    ]):
        v = render(sources['vocals'], anchors)
        # Keep natural vocal tone: no old 320Hz cut, treble shelf or compressor.
        v = process(v, 'highpass=f=65,equalizer=f=2800:t=q:w=0.7:g=1')
        music_anchors = anchors if index == 0 else [(59.08, 0)] + [(s, t + BEAT*SPEED) for s, t in anchors]
        m = process(render(sources['other'], music_anchors), 'highpass=f=200')
        music_target = target if index == 0 else target-BEAT
        # Match the chosen A balance using interior loudness, excluding fades.
        start_i, end_i = round((target+1)*SR), round((old_end-1.5)*SR)
        vocal_gain = rms(old_voice[start_i:end_i]) / rms(v[SR:-round(1.5*SR)])
        music_gain = rms(old_music[start_i:end_i]) / rms(m[round((1 + (BEAT if index else 0))*SR):-round(1.5*SR)]) * .85
        v = smooth(v * vocal_gain, .45 if index == 0 else .55, 1.1)
        m = smooth(m * music_gain, 1.0, 1.5)
        place(voice, v, target)
        # Pickup and following accompaniment are rendered continuously with
        # one envelope, avoiding a fresh fade at the next vocal entrance.
        place(music, m, music_target)
        edits.append({'source_anchors': anchors, 'project_start': target,
                      'project_end': target+len(v)/SR, 'speed_relative_to_A': SPEED,
                      'vocal_gain': vocal_gain, 'music_gain': music_gain,
                      'music_project_start': music_target, 'music_source_anchors': music_anchors})
    tracks['05_San_Francisco_natural_vocals'] = voice
    tracks['06_San_Francisco_music'] = music
    accents = np.zeros_like(voice)
    original, rate = sf.read(resolve_audio(SF), dtype='float32', always_2d=True)
    assert rate == SR
    highlight_edits = []
    # Source attacks measured in the instrumental introduction, before singing.
    for source_start, beats_before, level in [(4.41,20,.040),(8.75,12,.045),(4.41,6,.050)]:
        target = meta['drop_project_seconds'] - beats_before*BEAT
        clip = process(crop(original, source_start, source_start+.32), 'highpass=f=240')
        clip *= level/rms(clip)
        clip = smooth(clip,.012,.15)
        place(accents,clip,target)
        place(accents,clip*.28,target+BEAT/2)
        highlight_edits.append({'source_start':source_start,'source_end':source_start+.32,
                                'target':target,'echo_seconds':BEAT/2})
    swell = crop(original,6.58,7.38)[::-1].copy()
    swell = process(swell,'highpass=f=300,lowpass=f=6500')
    swell *= .045/rms(swell)
    swell = smooth(swell,.60,.12)
    swell_start = meta['drop_project_seconds']-3*BEAT
    place(accents,swell,swell_start)
    highlight_edits.append({'source_start':6.58,'source_end':7.38,'reverse':True,'target':swell_start})
    assert not np.any(accents[round(meta['drop_project_seconds']*SR):])
    tracks['07_San_Francisco_intro_highlights'] = accents
    mix = sum(x.astype('float64') for x in tracks.values())
    assert np.isfinite(mix).all()
    # Keep the other song at exactly the same level; lower only SF if necessary.
    sf_headroom_gain = 1.0
    if np.max(np.abs(mix)) > .96:
        backing = sum(x.astype('float64') for k,x in tracks.items() if 'DtMF' in k)
        overlay = mix-backing
        while np.max(np.abs(backing+overlay*sf_headroom_gain)) > .96:
            sf_headroom_gain *= .99
        for name in tracks:
            if 'San_Francisco' in name:
                tracks[name] *= sf_headroom_gain
    for name, track in tracks.items():
        write_wav(DEST / 'tracks' / f'{name}.wav',track)
    # Sum the quantized editing tracks so unity faders reproduce the WAV.
    mix = sum(sf.read(p,always_2d=True)[0] for p in sorted((DEST/'tracks').glob('*.wav')))
    assert np.max(np.abs(mix)) < 1
    write_wav(DEST/'mix.wav',mix)
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(DEST/'mix.wav'),
                    '-codec:a','libmp3lame','-b:a','320k',str(DEST/'mix.mp3')],check=True)
    result = subprocess.run(['ffmpeg','-v','error','-i',str(DEST/'mix.mp3'),'-f','f32le','pipe:1'],capture_output=True,check=True)
    mp3_audio=np.frombuffer(result.stdout,dtype='<f4')
    assert np.isfinite(mp3_audio).all() and np.max(np.abs(mp3_audio))<1
    for path in sorted((PARENT/'tracks').glob('*DtMF*.wav')):
        assert np.array_equal(sf.read(path)[0],sf.read(DEST/'tracks'/path.name)[0])
    verification={'duration_seconds':len(mix)/SR,'wav_peak':float(np.max(np.abs(mix))),
                  'mp3_peak':float(np.max(np.abs(mp3_audio))),'finite_no_clipping':True,
                  'dtmf_samples_unchanged':True,'pitch_ratio':1.0,'sf_speed_relative_to_A':SPEED,
                  'sf_headroom_gain':sf_headroom_gain,'track_count':len(tracks),
                  'preview_sha256':digest(DEST/'mix.mp3'),'model_sha256':model_hash,
                  'config_sha256':digest(model_path.with_suffix('.yaml'))}
    arrangement={'base':str(PARENT),'model':MODEL,'edits':edits,'intro_highlights':highlight_edits,
                 'vocal_filter':'highpass 65Hz; +1dB at 2.8kHz; no compression',
                 'music_filter':'highpass 200Hz; quiet full accompaniment from new two-way split',
                 'audition_status':'New extraction and lighter processing; quality improvement needs user audition'}
    (DEST/'arrangement.json').write_text(json.dumps(arrangement,indent=2)+'\n')
    (DEST/'verification.json').write_text(json.dumps(verification,indent=2)+'\n')
    (DEST/'START_HERE.txt').write_text('A-based revision: fresh Mel-Band Roformer vocals, gentler EQ, 3% faster San Francisco, intro sample accents.\nListen to mix.mp3 or lossless mix.wav. Seven tracks begin at timeline zero; import at unity gain.\nSan Francisco music is one quiet accompaniment layer; original separate stems remain in the parent package.\n')
    shutil.copyfile(DEST/'mix.mp3',REVIEW/'DtMF x San Francisco.mp3')
    print(json.dumps(verification,indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--force',action='store_true')
    build(parser.parse_args().force)
