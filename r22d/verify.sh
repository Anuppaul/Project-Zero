#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22d/SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22d/layout.py "$tmp"
python3 r22d/fixtures.py "$tmp"
for f in network.bin network.hex network.map reader reader.hex writer writer.hex; do cmp "r22d/$f" "$tmp/$f"; done
python3 r22d/test.py
python3 r22d/fixture_test.py
python3 r22d/bench.py summary r22d/run/samples.csv > "$tmp/summary"
cmp "$tmp/summary" r22d/run/summary.csv
