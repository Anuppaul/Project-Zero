#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30ch/SOURCE-SHA256SUMS
(cd r30ch && sha256sum -c SHA256SUMS)
sh r30cg/verify.sh
tmp=$(mktemp -d "$PWD/.r30ch-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30ch/build.py "$tmp/fixtures"
python3 -B r30ch/demo.py "$tmp/fixtures"
for f in r30ch/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30ch/test.py "$tmp/components.json" "$tmp/preview.png"
for f in components.json preview.png; do cmp "r30ch/$f" "$tmp/$f"; done
echo "R30-C-H bounded native Unicode word-layout lab subgate PASS; full text gate open"
