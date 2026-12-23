#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22h/SHA256SUMS
for stage in r22d2 r22f r22f1 r22g r22g1; do sha256sum -c "$stage/SHA256SUMS"; done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22h/layout.py "$tmp"
for f in network-sdk.bin network-sdk.bin.hex resolver.bin resolver.bin.hex exchange exchange.hex catalog.json; do cmp "r22h/$f" "$tmp/$f"; done
python3 r22h/check_catalog.py
python3 r22h/test.py
python3 r22h/bench.py summary r22h/run/launch.csv > "$tmp/launch-summary"
cmp "$tmp/launch-summary" r22h/run/launch-summary.csv
python3 r22h/memory.py summary r22h/run/memory.csv > "$tmp/memory-summary"
cmp "$tmp/memory-summary" r22h/run/memory-summary.csv
if [[ "${1:-}" == --full ]]; then
    for stage in r22d2 r22f r22f1 r22g1; do bash "$stage/verify.sh"; done
fi
