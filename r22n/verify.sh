#!/bin/sh
set -eu
cd "$(dirname "$0")"
(cd ../r22m && sha256sum -c SHA256SUMS)
(cd ../r22l && sha256sum -c SHA256SUMS)
(cd .. && sha256sum -c r22j/SHA256SUMS)
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp"
for f in lifecycle lifecycle-before lifecycle-after lifecycle-verified lifecycle-open exchange exchange-snapshot ping; do
 cmp "$tmp/$f" "$f"
 cmp "$tmp/$f.hex" "$f.hex"
done
python3 -u test.py
