#!/usr/bin/env bash
# Launch the existing Linux LMMS with WSLg-compatible PulseAudio libraries.
set -euo pipefail
project="${1:-/mnt/c/Users/ranve/Music/saun-di-tupac-remix/saun-di-tupac.mmp}"
app_run="/tmp/lmms-app/squashfs-root/AppRun"
config="/mnt/c/Users/ranve/Music/saun-di-tupac-remix/lmms-wsl.xml"
if [[ ! -x "$app_run" || ! -f "$project" || ! -f "$config" ]]; then
    echo "Missing existing LMMS extraction, remix project, or WSL configuration." >&2
    exit 1
fi
export LD_PRELOAD="/usr/lib/x86_64-linux-gnu/libpulse.so.0:/usr/lib/x86_64-linux-gnu/libpulse-simple.so.0${LD_PRELOAD:+:$LD_PRELOAD}"
cd "$(dirname "$project")"
exec "$app_run" --config "$config" --geometry 1200x850+80+60 "$project"
