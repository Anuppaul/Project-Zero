#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22b/SHA256SUMS
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
python3 r22b/layout.py "$tmp"
for f in client server client.hex server.hex client.map server.map; do cmp "r22b/$f" "$tmp/$f";done
python3 r22a/test.py r22b/client r22b/server
python3 r22b/test.py
python3 r22b/bench.py r22b/run summary | diff -u r22b/run/summary.csv -
python3 r22b/bench.py r22b/repeat summary | diff -u r22b/repeat/summary.csv -
