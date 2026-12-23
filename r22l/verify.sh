#!/bin/sh
set -eu
cd "$(dirname "$0")"
(cd ../r22k && sha256sum -c SHA256SUMS)
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp"
for f in verify verify.bin verify.hex verify.bin.hex; do cmp "$tmp/$f" "$f"; done
python3 test.py
