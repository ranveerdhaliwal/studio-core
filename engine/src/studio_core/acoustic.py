"""Map individual CC0 recordings to key and velocity ranges shared by the desk and SFZ."""

import io
import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile

from studio_core.sample_library import confined, sha256

RECEIPT = Path(__file__).resolve().parents[3] / "docs/research/data/acoustic-2026-12-26.json"


@lru_cache(maxsize=1024)
def _digest(path: Path, size: int, mtime_ns: int, ctime_ns: int) -> str:
    return sha256(path)


def zones(notes: list[dict]) -> list[dict]:
    """Use the nearest recorded pitch. At equal distances prefer the lower note."""
    quiet = {n["root"]: n for n in notes if n["layer"] == 0}
    loud = {n["root"]: n for n in notes if n["layer"] == 1}
    if not loud:
        bands = [(1, 127, quiet)]
    else:
        # Some bass pitches have only one take. Reuse it outside the louder range.
        high = {p: n for p, n in quiet.items() if p < min(loud) or p > max(loud)}
        bands = [(1, 79, quiet), (80, 127, high | loud)]
    result = []
    for low, high, samples in bands:
        roots = sorted(samples)
        left = 0
        for i, pitch in enumerate(roots):
            right = (pitch + roots[i + 1]) // 2 if i + 1 < len(roots) else 127
            note = samples[pitch]
            result.append(
                dict(
                    id=note["sha256"],
                    root=pitch,
                    lokey=left,
                    hikey=right,
                    lovel=low,
                    hivel=high,
                    gain=note["gain_db"],
                    tune=note.get("tune", 0),
                )
            )
            left = right + 1
    return result


def _recording(base: Path, row: dict) -> Path | None:
    try:
        path = confined(base, row["path"])
        stat = path.stat()
        if (
            stat.st_size == row["bytes"]
            and _digest(path, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns) == row["sha256"]
        ):
            return path
    except (ValueError, OSError):
        pass
    return None


def receipts(base: Path) -> dict:
    data = json.loads(base.read_text())
    expansion = base.with_name("acoustic-expansion-2026-12-27.json")
    if base.name == "acoustic-2026-12-26.json" and expansion.is_file():
        extra = json.loads(expansion.read_text())
        for key in ("downloads", "extractions"):
            data[key].extend(extra[key])
    return data


@lru_cache(maxsize=1)
def _notes(receipt: Path, modified: int) -> dict:
    data = receipts(receipt)
    return {r["sha256"]: r for r in data["downloads"] + data["extractions"] if "instrument" in r}


def recording(directory: Path, key: str) -> Path | None:
    """Resolve one key without scanning the whole library on every note-on."""
    base = directory / "acoustic"
    if not base.is_dir() or base.is_symlink() or not RECEIPT.is_file():
        return None
    row = _notes(RECEIPT, RECEIPT.stat().st_mtime_ns).get(key)
    return _recording(base, row) if row else None


def index(directory: Path) -> dict:
    base = directory / "acoustic"
    if not base.is_dir() or base.is_symlink() or not RECEIPT.is_file():
        return {}
    data = receipts(RECEIPT)
    groups = defaultdict(list)
    for row in data["downloads"] + data["extractions"]:
        if "instrument" in row:
            groups[row["instrument"]].append(row)
    entries = {}
    for name in sorted(groups):
        notes = groups[name]
        files = {}
        for row in notes:
            path = _recording(base, row)
            if path is None:
                break
            files[row["sha256"]] = {"path": path, "hidden": True}
        else:
            # Keep the representative take playable as a single waveform for pads and cuts.
            mapping = zones(notes)
            pitches = sorted({n["root"] for n in notes})
            center = pitches[len(pitches) // 2]
            demo = min(notes, key=lambda n: (abs(n["root"] - center), -n["layer"]))
            key = demo["sha256"]
            entries.update(files)
            entries[key] = dict(
                id=key,
                path=files[key]["path"],
                source=demo["provider"],
                name=name,
                kind="Percussion" if "kit" in demo else "Acoustic",
                kit=demo.get("kit"),
                pad=demo.get("pad"),
                bpm=None,
                duration=demo["duration"],
                root=demo["root"],
                zones=mapping,
                recordings=len(notes),
                page=demo.get("page") or data["sources"][demo["provider"]]["page"],
            )
    return entries


def instrument_zip(entries: dict, item: dict) -> bytes:
    """Preserve original WAVs. Express playback adjustments in the mapping."""
    output = io.BytesIO()
    lines = ["<global> ampeg_release=0.12 loop_mode=no_loop"]
    written = set()
    with ZipFile(output, "w") as archive:
        for z in item["zones"]:
            key = z["id"]
            filename = f"Samples/{key[:16]}.wav"
            if key not in written:
                archive.write(entries[key]["path"], filename)
                written.add(key)
            lines.append(
                "<region> lokey={lokey} hikey={hikey} pitch_keycenter={root} "
                "lovel={lovel} hivel={hivel} tune={tune} volume={gain} ".format(**z)
                + f"sample={filename}"
            )
        archive.writestr(item["name"] + ".sfz", "\n".join(lines) + "\n")
        archive.writestr(
            "Source.txt", f"{item['name']} / {item['source']} / CC0-1.0\n{item['page']}\n"
        )
    return output.getvalue()
