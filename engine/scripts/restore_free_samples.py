"""Verify or restore the anonymous free-sample starter selection; no accounts."""

import argparse
import json
from pathlib import Path

from studio_core.sample_library import sync_library


def main():
    engine = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["verify", "restore"])
    parser.add_argument(
        "--root", type=Path, default=engine / "studio-shared/sample-library/free-starter"
    )
    parser.add_argument("--receipts", type=Path, default=engine.parent / "docs/research/data")
    parser.add_argument("--snapshot", default="2026-11-03")
    parser.add_argument("--provider", action="append", help="Select a provider; may be repeated")
    parser.add_argument("--force", action="store_true", help="Replace mismatched recorded files")
    args = parser.parse_args()
    prefix = f"free-sounds-{args.snapshot}-"
    downloads = json.loads((args.receipts / (prefix + "downloads.json")).read_text())
    extractions = json.loads((args.receipts / (prefix + "extraction.json")).read_text())
    result = sync_library(
        args.root,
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
