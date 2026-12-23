#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${DISPLAY:?Use a dedicated X11 test display}"
out=${1:-r18/local}
mkdir "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export XDG_DATA_HOME="$tmp/data" XDG_CONFIG_HOME="$tmp/config" XDG_CACHE_HOME="$tmp/cache"
export GDK_BACKEND=x11 G_DEBUG=fatal-warnings NO_AT_BRIDGE=1 GTK_A11Y=none GSETTINGS_BACKEND=memory LC_ALL=C.UTF-8
sha256sum -c r17/run/baseline.sha256
bash r18/build.sh | cmp - r18/resources
python3 r18/bench.py "$out" paired
python3 r18/bench.py "$out" trace
python3 r18/check.py "$out" | tee "$out/summary.txt"
