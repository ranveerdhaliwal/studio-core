"""Make a separate native-Windows LMMS project, preserving the source project.

Run inside WSL. Existing Windows projects are left untouched unless --force is
explicitly supplied, so launching again cannot overwrite notes recorded there.
"""

from __future__ import annotations

import argparse
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path


def windows_path(path: Path) -> str:
    return subprocess.check_output(
        ["wslpath", "-w", str(path.resolve())], text=True,
    ).strip().replace("\\", "/")


def resolve_sample(reference: str, project: Path) -> Path:
    if len(reference) > 2 and reference[1] == ":":
        reference = subprocess.check_output(["wslpath", "-u", reference], text=True).strip()
    path = Path(reference)
    candidates = [path] if path.is_absolute() else [project.parent / path, project.parent / "samples" / path]
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    raise FileNotFoundError(f"Cannot resolve sample {reference!r} in {project}")


def prepare(source: Path, output: Path, *, force: bool = False) -> Path:
    source, output = source.resolve(), output.resolve()
    if source == output:
        raise ValueError("Use a separate Windows project filename to preserve the original")
    if output.exists() and not force:
        print(f"Windows project already exists; preserving edits: {output}")
        return output
    project = ET.parse(source)
    count = 0
    for element in project.iter():
        reference = element.get("src")
        if reference:
            element.set("src", windows_path(resolve_sample(reference, source)))
            count += 1
    output.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(project)
    temporary = output.with_suffix(output.suffix + ".tmp")
    project.write(temporary, encoding="UTF-8", xml_declaration=True)
    temporary.replace(output)
    print(f"Prepared {count} sample references: {output}")
    print(f"Windows: {windows_path(output)}")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=Path(
        "/mnt/c/Users/ranve/Music/saun-di-tupac-remix/saun-di-tupac.mmp",
    ))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--force", action="store_true", help="Replace an existing Windows copy")
    args = parser.parse_args()
    output = args.output or args.source.with_name(args.source.stem + "-windows.mmp")
    prepare(args.source, output, force=args.force)
