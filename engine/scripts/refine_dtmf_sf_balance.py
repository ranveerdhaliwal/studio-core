"""Quieter accents, fuller/faster SF and an earlier musical fade with fixed words."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess

import numpy as np
import soundfile as sf

from align_saun_tupac import warp
from build_dtmf_san_francisco import BEAT, OUT, SF, SR, crop, place
from build_dtmf_san_francisco_layered import process, write_wav
from build_dtmf_sf_natural import REVIEW, digest, smooth
from studio_core.library import resolve_audio

BASE = OUT / '08_natural_faster'
DEST = OUT / '09_faster_fuller_blend'
EXTRA_SPEED = 1.04
PROTECTED_ENTRY = .45


def retime(source, anchors):
    start, end = anchors[0][0], anchors[-1][0]
    mapping = np.rint([((s-start)*SR,t*SR) for s,t in anchors]).astype('uint32')
    return warp(crop(source,start,end),SR,mapping)


def build(force=False):
    if (DEST/'verification.json').exists() and not force:
        print(f'Existing revision preserved: {DEST}')
        return
    (DEST/'tracks').mkdir(parents=True,exist_ok=True)
    previous=json.loads((BASE/'arrangement.json').read_text())
    base_tracks={p.stem:sf.read(p,dtype='float32',always_2d=True)[0]
                 for p in sorted((BASE/'tracks').glob('*.wav'))}
    frames=len(next(iter(base_tracks.values())))
    tracks={k:v.copy() for k,v in base_tracks.items() if 'DtMF' in k}
    vocals,rate=sf.read(resolve_audio(SF,stem='mel_roformer_vocals'),dtype='float32',always_2d=True)
    assert rate==SR
    instrumental,rate=sf.read(resolve_audio(SF,stem='mel_roformer_other'),dtype='float32',always_2d=True)
    assert rate==SR
    voice=np.zeros((frames,2),dtype='float32')
    music=np.zeros_like(voice)
    edits=[]
    for index,old in enumerate(previous['edits']):
        anchors=old['source_anchors']
        old_speed=old['speed_relative_to_A']
        target=old['project_start']
        # Hold the opening syllable's timing, then accelerate the remaining phrase.
        hold=PROTECTED_ENTRY if index==0 else 0
        source_hold=anchors[0][0]+hold*old_speed*(anchors[1][0]-anchors[0][0])/anchors[1][1]
        mapping=[(anchors[0][0],0)]
        if hold:
            mapping.append((source_hold,hold))
        mapping += [(s,hold+(t/old_speed-hold)/EXTRA_SPEED) for s,t in anchors[1:]]
        v=process(retime(vocals,mapping),'highpass=f=65,equalizer=f=2800:t=q:w=0.7:g=1')
        v=smooth(v*old['vocal_gain'],.45 if index==0 else .55,1.1)
        if index==0:
            # Preserve the delivered first syllable exactly; a 50ms splice
            # merges into the newly rendered source without moving its entrance.
            begin=round(target*SR)
            n=round(.40*SR)
            cross=round(.05*SR)
            reference=base_tracks['05_San_Francisco_natural_vocals'][begin:begin+n+cross]
            v[:n]=reference[:n]
            w=np.linspace(0,1,cross,dtype='float32')[:,None]
            v[n:n+cross]=reference[n:n+cross]*(1-w)+v[n:n+cross]*w
            assert np.array_equal(v[:n],reference[:n])
        place(voice,v,target)
        preroll=1.8 if index==0 else BEAT
        source_start=anchors[0][0]-preroll*old_speed*(anchors[1][0]-anchors[0][0])/anchors[1][1] if index==0 else 59.08
        music_map=[(source_start,0)]+[(s,t+preroll) for s,t in mapping]
        m=process(retime(instrumental,music_map),'highpass=f=200')
        m=smooth(m*old['music_gain']*10**(1.5/20),2.4 if index==0 else 1.5,1.5)
        place(music,m,target-preroll)
        edits.append({'vocal_start':target,'vocal_end':target+len(v)/SR,
                      'vocal_source_target_anchors':mapping,'music_source_target_anchors':music_map,
                      'music_start':target-preroll,'music_fade_in_seconds':2.4 if index==0 else 1.5,
                      'vocal_entry_preserved_seconds':hold,'speed_after_entry_relative_to_previous':EXTRA_SPEED})
    tracks['05_San_Francisco_natural_vocals']=voice
    tracks['06_San_Francisco_music']=music
    tracks['07_San_Francisco_intro_highlights']=base_tracks['07_San_Francisco_intro_highlights']*10**(-2/20)
    mix=sum(t.astype('float64') for t in tracks.values())
    assert np.isfinite(mix).all() and np.max(np.abs(mix))<.98, 'Rebalance before delivery: insufficient headroom'
    for name,track in tracks.items():
        write_wav(DEST/'tracks'/f'{name}.wav',track)
    mix=sum(sf.read(p,always_2d=True)[0] for p in (DEST/'tracks').glob('*.wav'))
    write_wav(DEST/'mix.wav',mix)
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(DEST/'mix.wav'),'-codec:a','libmp3lame','-b:a','320k',str(DEST/'mix.mp3')],check=True)
    decoded=subprocess.run(['ffmpeg','-v','error','-i',str(DEST/'mix.mp3'),'-f','f32le','pipe:1'],capture_output=True,check=True)
    audio=np.frombuffer(decoded.stdout,dtype='<f4')
    assert np.isfinite(audio).all() and np.max(np.abs(audio))<1
    for name in tracks:
        if 'DtMF' in name:
            assert np.array_equal(sf.read(BASE/'tracks'/f'{name}.wav')[0],sf.read(DEST/'tracks'/f'{name}.wav')[0])
    verification={'wav_peak':float(np.max(np.abs(mix))),'mp3_peak':float(np.max(np.abs(audio))),
                  'duration_seconds':frames/SR,'track_count':len(tracks),'finite_no_clipping':True,
                  'dtmf_unchanged':True,'first_vocal_400ms_sample_identical':True,
                  'first_vocal_start_seconds':edits[0]['vocal_start'],
                  'extra_speed_after_opening_syllable':EXTRA_SPEED,'pitch_ratio':1.0,
                  'intro_accents_change_db':-2,'sf_music_change_db':1.5,
                  'preview_sha256':digest(DEST/'mix.mp3')}
    (DEST/'verification.json').write_text(json.dumps(verification,indent=2)+'\n')
    (DEST/'arrangement.json').write_text(json.dumps({'base':str(BASE),'edits':edits,'changes':verification},indent=2)+'\n')
    (DEST/'START_HERE.txt').write_text('Latest blend: intro accents -2dB, SF backing +1.5dB, SF delivery another 4% faster after the opening syllable.\nFirst words keep their position; music starts 1.8s before them with a 2.4s fade.\nSeven aligned PCM24 WAVs in tracks reproduce mix.wav at unity faders. Listen to mix.mp3.\n')
    shutil.copyfile(DEST/'mix.mp3',REVIEW/'DtMF x San Francisco.mp3')
    print(json.dumps(verification,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--force',action='store_true')
    build(parser.parse_args().force)
