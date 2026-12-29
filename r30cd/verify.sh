#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cd/SOURCE-SHA256SUMS
(cd r30cd && sha256sum -c SHA256SUMS)
sh r30cc/verify.sh
tmp=$(mktemp -d "$PWD/.r30cd-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cd/build.py "$tmp/fixtures"
python3 -B r30cd/demo.py "$tmp/fixtures"
for f in r30cd/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cd/test.py "$tmp/components.json" "$tmp/preview.png"
for f in components.json preview.png; do cmp "r30cd/$f" "$tmp/$f"; done
echo "R30-C-D LTR visual cluster/caret/hit/selection lab subgate PASS; full text gate open"
