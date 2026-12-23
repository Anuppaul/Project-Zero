#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22g/SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22g/layout.py "$tmp"
for f in client client.hex engine.bin engine.hex engine.map; do cmp "r22g/$f" "$tmp/$f"; done
python3 r22g/test.py
python3 r22g/bench.py summary r22g/run > "$tmp/summary"
cmp "$tmp/summary" r22g/run/summary.csv
