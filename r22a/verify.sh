#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
python3 layout.py "$tmp"
for f in client server client.hex server.hex client.map server.map; do cmp "$f" "$tmp/$f"; done
sha256sum -c SHA256SUMS
python3 test.py
