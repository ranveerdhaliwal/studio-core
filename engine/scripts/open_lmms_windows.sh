#!/usr/bin/env bash
# Run native Windows LMMS from the WSL repo; no second Codex session is needed.
set -euo pipefail
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
default_project="/mnt/c/Users/ranve/Music/saun-di-tupac-remix/saun-di-tupac-windows.mmp"
recording_project="${default_project%-windows.mmp}-recording-windows.mmp"
if [[ -f "$recording_project" ]]; then default_project="$recording_project"; fi
full_project="/mnt/c/Users/ranve/Music/saun-di-tupac-full-remix/saun-di-tupac-full-windows.mmp"
if [[ -f "$full_project" ]]; then default_project="$full_project"; fi
tight_project="${full_project%-full-windows.mmp}-tight-windows.mmp"
if [[ -f "$tight_project" ]]; then default_project="$tight_project"; fi
project="${1:-$default_project}"
if [[ ! -f "$project" ]]; then
    python3 "$script_dir/prepare_lmms_windows.py" --output "$project"
fi
exe="${LMMS_WINDOWS_EXE:-}"
if [[ -z "$exe" ]]; then
    for candidate in \
        "/mnt/c/Users/ranve/AppData/Local/Programs/LMMS/lmms.exe" \
        "/mnt/c/Program Files/LMMS/lmms.exe" \
        "/mnt/c/Program Files (x86)/LMMS/lmms.exe"; do
        if [[ -f "$candidate" ]]; then exe="$candidate"; break; fi
    done
fi
if [[ -z "$exe" || ! -f "$exe" ]]; then
    echo "Native Windows LMMS not found. Set LMMS_WINDOWS_EXE to its WSL executable path." >&2
    exit 1
fi
win_project="$(wslpath -w "$project")"
config="$(dirname "$project")/lmms-windows.xml"
cd "$(dirname "$project")"
if [[ -f "$config" ]]; then
    exec "$exe" --config "$(wslpath -w "$config")" "$win_project"
fi
exec "$exe" "$win_project"
