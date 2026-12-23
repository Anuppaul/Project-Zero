#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22j/SHA256SUMS
sha256sum -c r22i/SHA256SUMS
sha256sum -c r22h/SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22j/layout.py "$tmp"
for f in network-sdk-v1.1.bin loader.bin resolver.bin exchange ping lifecycle lifecycle-before lifecycle-after; do cmp "r22j/$f" "$tmp/$f"; cmp "r22j/$f.hex" "$tmp/$f.hex"; done
python3 r22j/test.py
python3 r22j/baseline_test.py
python3 r22j/bench.py summary r22j/run/transactions.csv > "$tmp/summary"
cmp "$tmp/summary" r22j/run/summary.csv
python3 r22j/memory.py summary r22j/run/memory.csv > "$tmp/memory-summary"
cmp "$tmp/memory-summary" r22j/run/memory-summary.csv
if [[ "${1:-}" == --full ]]; then bash r22i/verify.sh --full; fi
