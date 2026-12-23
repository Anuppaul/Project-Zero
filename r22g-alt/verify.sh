#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
python3 layout.py "$tmp"
for f in client client.hex engine.bin engine.hex engine.map; do cmp "$f" "$tmp/$f"; done
readelf -h -l -d client
echo 'literal byte layout and frozen bootstrap exact'
