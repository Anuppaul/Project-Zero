#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd ../r26b && sha256sum -c SHA256SUMS) > "$tmp/r26b-replay.txt"
cmp run/r26b-hash-replay.txt "$tmp/r26b-replay.txt"
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
