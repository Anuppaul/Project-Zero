#!/bin/sh
set -eu
cd "$(dirname "$0")"
(cd ../r22q && sha256sum -c SHA256SUMS)
(cd ../r22p && sha256sum -c SHA256SUMS)
(cd ../r22o && sha256sum -c SHA256SUMS)
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp"
for f in cache cache-before cache-after; do
 cmp "$tmp/$f" "$f"; cmp "$tmp/$f.hex" "$f.hex"
done
python3 -u test.py
