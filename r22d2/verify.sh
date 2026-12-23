#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22d2/SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22d2/resolver.py "$tmp"
python3 r22d2/fixtures.py "$tmp"
for f in resolver.bin resolver.hex resolver.map bootstrap.bin bootstrap.hex bootstrap.map reader reader.hex writer writer.hex; do cmp "r22d2/$f" "$tmp/$f"; done
python3 r22d2/test.py
python3 r22d2/fixture_test.py
python3 r22d2/bench.py summary r22d2/run/samples.csv > "$tmp/summary"
cmp "$tmp/summary" r22d2/run/summary.csv
