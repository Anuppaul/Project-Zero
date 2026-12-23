#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22f/SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22f/layout.py "$tmp"
for f in engine.bin engine.hex engine.map server server.hex; do cmp "r22f/$f" "$tmp/$f"; done
python3 r22f/test.py
python3 r22f/bench.py summary r22f/run > "$tmp/summary"
cmp "$tmp/summary" r22f/run/summary.csv
