#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd ../r27a && sha256sum -c SHA256SUMS) > "$tmp/r27a-replay.txt"
cmp run/r27a-hash-replay.txt "$tmp/r27a-replay.txt"
python3 test.py "$tmp/cases.csv" "$tmp/screenshot.png"
cmp run/cases.csv "$tmp/cases.csv"
# Screenshot is actual lab visual evidence; font rendering can differ across display installations.
test -s "$tmp/screenshot.png"
