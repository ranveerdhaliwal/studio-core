"""Verify or restore the anonymous free-sample starter selection; no accounts."""

import argparse
import json
from pathlib import Path

from studio_core.acoustic import receipts
from studio_core.sample_library import sync_library


def main():
    engine = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["verify", "restore"])
    parser.add_argument("--root", type=Path, help="Override the destination for this collection")
    parser.add_argument("--receipts", type=Path, default=engine.parent / "docs/research/data")
    parser.add_argument("--acoustic", action="store_true", help="Use the CC0 instrument bank")
    parser.add_argument("--snapshot", help="Override the collection receipt date")
    parser.add_argument("--provider", action="append", help="Select a provider; may be repeated")
    parser.add_argument("--force", action="store_true", help="Replace mismatched recorded files")
    args = parser.parse_args()
    from studio_core.config import get_settings

    library = engine / get_settings().studio_shared_root / "sample-library"
    if args.acoustic:
        snapshot = args.snapshot or "2026-12-26"
        receipt = receipts(args.receipts / f"acoustic-{snapshot}.json")
        downloads, extractions = receipt["downloads"], receipt["extractions"]
        default = library / "acoustic"
    else:
        prefix = f"free-sounds-{args.snapshot or '2026-11-03'}-"
        downloads = json.loads((args.receipts / (prefix + "downloads.json")).read_text())
        extractions = json.loads((args.receipts / (prefix + "extraction.json")).read_text())
        default = library / "free-starter"
    result = sync_library(
        args.root or default,
        downloads,
        extractions,
        restore=args.action == "restore",
        force=args.force,
        providers=set(args.provider or []),
    )
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
