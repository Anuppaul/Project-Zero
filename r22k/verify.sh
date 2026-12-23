#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp"
for f in loader.bin lifecycle lifecycle-before lifecycle-after lifecycle-open; do
 cmp "$f" "$tmp/$f"
 cmp "$f.hex" "$tmp/$f.hex"
done
python3 test.py
