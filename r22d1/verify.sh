#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22d1/SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22d1/layout.py "$tmp"
python3 r22d1/fixtures.py "$tmp"
for f in network.bin network.hex network.map reader reader.hex writer writer.hex; do cmp "r22d1/$f" "$tmp/$f"; done
python3 r22d1/test.py
python3 r22d1/fixture_test.py
python3 r22d1/bench.py summary r22d1/run/samples.csv > "$tmp/summary"
cmp "$tmp/summary" r22d1/run/summary.csv
