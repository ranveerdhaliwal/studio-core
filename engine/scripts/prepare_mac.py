"""Create and verify a private Mac transfer in the ignored transfer folder."""

import os
import subprocess
import tempfile
from pathlib import Path

from studio_core.config import get_settings
from studio_core.mac_transfer import build, verify
from studio_core.sample_library import sha256


def main():
    repo = Path(__file__).resolve().parents[2]
    shared = (repo / "engine" / get_settings().studio_shared_root).resolve()
    if not (shared / "sample-library").is_dir():
        raise SystemExit(f"No local library in {shared}")
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=repo):
        raise SystemExit("Commit or stash checkout changes before building a snapshot.")
    target = repo / "transfer"
    target.mkdir(exist_ok=True)
    if target.resolve().is_relative_to(shared):
        raise SystemExit("Choose a shared root separate from transfer/")
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        path = Path(tmp) / "Sample Desk Mac.zip"
        build(repo, shared, path)
        info = verify(path)
        output = target / f"Sample Desk Mac {info['revision'][:8]}.zip"
        if output.exists():
            raise SystemExit(f"Keep or rename the existing snapshot first: {output}")
        os.replace(path, output)
        digest = sha256(output)
        output.with_suffix(".zip.sha256").write_text(f"{digest}  {output.name}\n")
        print(output, output.stat().st_size, info["sounds"], len(info["sha256"]), digest)


if __name__ == "__main__":
    main()
