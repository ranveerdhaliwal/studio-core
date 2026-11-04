"""Index the downloaded free-starter selection; make local previews and a tour.

Run from engine/. Uses saved download/extraction receipts, not network access.
Original downloads remain unchanged. Generated previews are peak-matched copies.
"""

import argparse
import hashlib
import html
import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import quote

import numpy as np
import soundfile as sf

ENGINE = Path(__file__).resolve().parents[1]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=ENGINE / "studio-shared/sample-library/free-starter"
    )
    parser.add_argument(
        "--kit", type=Path, default=ENGINE / "studio-shared/instruments/tujhe-piano-keyboard-test"
    )
    parser.add_argument("--kit-url", default="https://www.youtube.com/watch?v=005od2S9Lj4")
    parser.add_argument("--no-kit", action="store_true")
    args = parser.parse_args()
    ROOT = args.root.resolve()
    KIT = args.kit.resolve()
    downloads = json.loads((ROOT / "downloads.json").read_text())
    extracted = json.loads((ROOT / "extraction.json").read_text())
    origins = {x["path"]: x for x in downloads if x["state"] == "downloaded"}
    candidates = []
    for x in downloads:
        if x["state"] == "downloaded" and Path(x["path"]).suffix.lower() in {
            ".wav",
            ".aiff",
            ".mp3",
        }:
            candidates.append((ROOT / x["path"], x))
    for x in extracted:
        if Path(x["path"]).suffix.lower() in {".wav", ".aiff", ".mp3"}:
            candidates.append((ROOT / x["path"], origins[x["archive"]]))
    for p in [] if args.no_kit else sorted(KIT.glob("[0-9]*.wav")):
        candidates.append((p, {"provider": "our-song-kit", "page": args.kit_url}))
    preview = ROOT / "previews"
    preview.mkdir(exist_ok=True)
    items, audio = [], {}
    for p, origin in candidates:
        raw, rate = sf.read(p, always_2d=True)
        if not np.isfinite(raw).all() or raw.size == 0:
            raise ValueError(f"Invalid audio: {p}")
        peak = float(np.max(np.abs(raw)))
        if peak == 0:
            raise ValueError(f"Silent audio: {p}")
        sha = digest(p)
        dest = preview / (sha[:16] + ".mp3")
        gain = min(0.6 / peak, 8)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(p),
                "-af",
                f"volume={gain}",
                "-ar",
                "44100",
                "-ac",
                "2",
                "-codec:a",
                "libmp3lame",
                "-b:a",
                "192k",
                str(dest),
            ],
            check=True,
        )
        decoded = preview / "decode-check.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(dest), str(decoded)], check=True)
        y, sr = sf.read(decoded, always_2d=True)
        decoded.unlink()
        if not np.isfinite(y).all() or np.max(np.abs(y)) >= 1:
            raise ValueError(f"Preview clip: {p}")
        provider = origin["provider"]
        category = {
            "freepats": "Instrument",
            "weresax": "Instrument",
            "vsco": "Instrument",
            "iowa": "Instrument",
            "producer-space": "Voice / FX",
            "our-song-kit": "Song-derived instrument",
            "sampleradar": "Drum / percussion",
            "sampletopia": "Drum / percussion",
            "kb6": "Drum / percussion",
            "philharmonia": "Drum / percussion",
        }.get(provider, "Sample")
        bpm = re.search(r"(\d+)BPM", p.name, re.I)
        if bpm:
            category = "Beat loop"
        item = dict(
            name=p.stem,
            provider=provider,
            kind=category,
            bpm=int(bpm[1]) if bpm else None,
            duration=round(len(raw) / rate, 3),
            sample_rate=rate,
            channels=raw.shape[1],
            original_peak=peak,
            sha256=sha,
            source_page=origin["page"],
            original=os.path.relpath(p, ROOT),
            preview=str(dest.relative_to(ROOT)),
            preview_sha256=digest(dest),
            decoded_preview_peak=float(np.max(np.abs(y))),
        )
        items.append(item)
        audio[sha] = y
    (ROOT / "catalog.json").write_text(json.dumps(items, indent=2) + "\n")
    # A small audition of three examples from each external source. Originals
    # stay intact; only tour excerpts have silence trimmed and edges faded.
    order = [
        "sampleradar",
        "sampletopia",
        "kb6",
        "freepats",
        "vsco",
        "weresax",
        "iowa",
        "philharmonia",
        "producer-space",
    ]
    order += sorted({x["provider"] for x in items} - set(order) - {"our-song-kit"})
    tour, cues, t = [], [], 0.0
    for provider in order:
        chosen = [x for x in items if x["provider"] == provider]
        if provider == "freepats":
            chosen = [x for x in chosen if x["name"] in ["C4_ff", "C5_ff", "G3_pp"]]
        for x in chosen[:3]:
            y = audio[x["sha256"]]
            active = np.flatnonzero(np.max(np.abs(y), axis=1) > 0.004)
            start = max(0, int(active[0]) - 220) if len(active) else 0
            y = y[start : start + 44100 * 3].copy()
            fade = min(441, len(y) // 4)
            if fade:
                y[:fade] *= np.linspace(0, 1, fade)[:, None]
                y[-fade:] *= np.linspace(1, 0, fade)[:, None]
            cues.append(dict(at=round(t, 3), provider=provider, name=x["name"], sha256=x["sha256"]))
            tour.extend([y, np.zeros((22050, 2))])
            t += len(y) / 44100 + 0.5
    if not tour:
        raise ValueError("No external audio available; restore a provider first")
    y = np.concatenate(tour)
    sf.write(ROOT / "starter-tour.wav", y, 44100, subtype="PCM_24")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(ROOT / "starter-tour.wav"),
            "-codec:a",
            "libmp3lame",
            "-b:a",
            "320k",
            str(ROOT / "starter-tour.mp3"),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(ROOT / "starter-tour.mp3"),
            str(ROOT / "tour-check.wav"),
        ],
        check=True,
    )
    check, sr = sf.read(ROOT / "tour-check.wav")
    (ROOT / "tour-check.wav").unlink()
    if not np.isfinite(check).all() or np.max(np.abs(check)) >= 1:
        raise ValueError("Tour MP3 verification failed")
    (ROOT / "tour-cues.json").write_text(json.dumps(cues, indent=2) + "\n")
    summary = dict(
        items=len(items),
        providers=dict(Counter(x["provider"] for x in items)),
        duration=len(y) / 44100,
        decoded_mp3_peak=float(np.max(np.abs(check))),
        tour_sha256=digest(ROOT / "starter-tour.mp3"),
        status="decoded and checked; subjective quality awaits audition",
    )
    (ROOT / "verification.json").write_text(json.dumps(summary, indent=2) + "\n")
    cards = []
    for x in items:
        esc = html.escape
        label = f"{x['name']} {x['provider']} {x['kind']} {x['bpm'] or ''}".lower()
        tags = f"{x['provider']} · {x['kind']} · {x['duration']}s"
        if x["bpm"]:
            tags += f" · {x['bpm']} BPM"
        cards.append(
            f'<article data-search="{esc(label, quote=True)}" data-provider="{esc(x["provider"])}" data-kind="{esc(x["kind"])}"><h2>{esc(x["name"])}</h2><p>{esc(tags)}</p><audio controls preload="none" src="{quote(x["preview"])}"></audio><p><a href="{quote(x["original"])}" download>Original audio</a> · <a href="{esc(x["source_page"], quote=True)}" target="_blank" rel="noopener">Source</a></p></article>'
        )
    providers = "".join(
        f"<option>{html.escape(x)}</option>" for x in sorted(set(x["provider"] for x in items))
    )
    kinds = "".join(
        f"<option>{html.escape(x)}</option>" for x in sorted(set(x["kind"] for x in items))
    )
    template = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Our sound shelf</title>
<style>body{font:16px system-ui;background:#101820;color:#e8f1ee;margin:0 auto;padding:32px;max-width:1200px}h1{font-size:36px}p{color:#b5c6c2}a{color:#87e6c3}input,select{padding:12px;background:#21313a;color:white;border:1px solid #52666e;border-radius:8px;max-width:90%}nav{display:flex;gap:12px;flex-wrap:wrap;position:sticky;top:0;background:#101820;padding:16px 0}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px}article{padding:18px;background:#1b2931;border:1px solid #31464e;border-radius:12px;overflow-wrap:anywhere}article[hidden]{display:none}h2{font-size:17px;margin-top:0}audio{width:100%}.intro{max-width:850px}</style>
<h1>Our sound shelf</h1><p class="intro">A small collection of free instruments, beats, percussion and unusual sounds, plus any song-derived keyboard notes included in this collection. Search a sound, provider or BPM. Previews are level-matched; original downloads keep their original levels. No accounts, subscriptions or network access needed to audition these files.</p>
<p><a href="starter-tour.mp3">Play the starter tour</a>__KIT_LINK__</p>
<nav><input id="search" aria-label="Search sounds" placeholder="Search: flute, kick, 95…"><select id="provider" aria-label="Source"><option value="">All sources</option>__PROVIDERS__</select><select id="kind" aria-label="Sound type"><option value="">All types</option>__KINDS__</select></nav><p id="count"></p><main>__CARDS__</main>
<script>const cards=[...document.querySelectorAll('article')];const search=document.querySelector('#search'),provider=document.querySelector('#provider'),kind=document.querySelector('#kind');function filter(){const terms=search.value.toLowerCase().trim().split(/\\s+/);let n=0;for(const c of cards){c.hidden=!(terms.every(t=>c.dataset.search.includes(t))&&(!provider.value||provider.value===c.dataset.provider)&&(!kind.value||kind.value===c.dataset.kind));if(!c.hidden)n++}document.querySelector('#count').textContent=n+' sounds'}for(const el of [search,provider,kind])el.addEventListener('input',filter);document.addEventListener('play',e=>{if(e.target.tagName==='AUDIO')for(const a of document.querySelectorAll('audio'))if(a!==e.target)a.pause()},true);filter();</script></html>"""
    kit_link = ""
    if not args.no_kit and (KIT / "keyboard-demo.mp3").is_file():
        kit_link = (
            ' · <a href="'
            + quote(os.path.relpath(KIT / "keyboard-demo.mp3", ROOT))
            + '">Play the keyboard test</a>'
        )
    (ROOT / "index.html").write_text(
        template.replace("__PROVIDERS__", providers)
        .replace("__KINDS__", kinds)
        .replace("__KIT_LINK__", kit_link)
        .replace("__CARDS__", "".join(cards))
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
