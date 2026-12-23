#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22e/SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22e/layout.py "$tmp"
for f in client client.hex server server.hex; do cmp "r22e/$f" "$tmp/$f"; done
python3 r22e/test.py
python3 r22e/bench.py summary r22e/run > "$tmp/summary"
cmp "$tmp/summary" r22e/run/summary.csv
