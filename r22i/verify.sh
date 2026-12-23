#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22i/SHA256SUMS
sha256sum -c r22h/SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22i/layout.py "$tmp"
for f in sha256.bin sha256.bin.hex loader.bin loader.bin.hex exchange exchange.hex; do cmp "r22i/$f" "$tmp/$f"; done
python3 r22i/test.py
python3 r22i/bench.py summary r22i/run/launch.csv > "$tmp/launch-summary"
cmp "$tmp/launch-summary" r22i/run/launch-summary.csv
python3 r22i/memory.py summary r22i/run/memory.csv > "$tmp/memory-summary"
cmp "$tmp/memory-summary" r22i/run/memory-summary.csv
if [[ "${1:-}" == --full ]]; then bash r22h/verify.sh --full; fi
