#!/bin/sh
set -eu
cd "$(dirname "$0")"
for d in ../r22r ../r22q ../r22p ../r22o; do (cd "$d" && sha256sum -c SHA256SUMS); done
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp"
for f in exchange exchange-snapshot ping; do
 cmp "$tmp/$f" "$f"; cmp "$tmp/$f.hex" "$f.hex"
done
python3 -u test.py
