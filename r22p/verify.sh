#!/bin/sh
set -eu
cd "$(dirname "$0")"
(cd ../r22o && sha256sum -c SHA256SUMS)
(cd ../r22l && sha256sum -c SHA256SUMS)
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp"
for f in lifecycle lifecycle-before lifecycle-after lifecycle-anchor-synced lifecycle-cache-before lifecycle-cache-after exchange exchange-snapshot ping; do
 cmp "$tmp/$f" "$f"
 cmp "$tmp/$f.hex" "$f.hex"
done
python3 -u test.py
