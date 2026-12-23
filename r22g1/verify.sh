#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22g1/SHA256SUMS
sha256sum -c r22g/SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22g1/layout.py "$tmp"
for f in client-16k client-16k.hex client-64k client-64k.hex; do cmp "r22g1/$f" "$tmp/$f"; done
python3 r22g1/test.py
python3 r22g1/bench.py summary r22g1/run > "$tmp/summary"
cmp "$tmp/summary" r22g1/run/summary.csv
