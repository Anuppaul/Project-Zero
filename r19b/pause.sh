#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
bash r19b/build.sh probe >"$tmp/resources"
chmod +x "$tmp/resources"
sed '/events.append/i\        if event > 4: continue' r14/trace_events.py >"$tmp/test.py"
python3 "$tmp/test.py" "$tmp/resources"
