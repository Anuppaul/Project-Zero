#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd ../r24d && sha256sum -c SHA256SUMS) > "$tmp/r24d-replay.txt"
cmp run/r24d-hash-replay.txt "$tmp/r24d-replay.txt"
(cd dist && sha256sum -c SHA256SUMS)
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
