#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for d in r24a r25a r25b r25c r25d r25e r25f; do
 (cd "../$d" && sha256sum -c SHA256SUMS) > "$tmp/$d-hash-replay.txt"
 cmp "run/$d-hash-replay.txt" "$tmp/$d-hash-replay.txt"
done
python3 rebuild.py > "$tmp/rebuild.txt"
cmp run/rebuild.txt "$tmp/rebuild.txt"
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
