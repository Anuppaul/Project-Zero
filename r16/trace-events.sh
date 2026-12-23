#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
export G_DEBUG=fatal-warnings GSETTINGS_BACKEND=memory XDG_DATA_HOME="$d/data" NO_AT_BRIDGE=1
python3 build_probe.py r16 --mode events >"$d/resources"
chmod +x "$d/resources"
python3 ../r14/trace_events.py "$d/resources"
