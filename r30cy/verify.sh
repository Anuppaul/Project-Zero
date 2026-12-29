#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cy/SOURCE-SHA256SUMS
(cd r30cy && sha256sum -c SHA256SUMS)
sh r30cx/verify.sh
tmp=$(mktemp -d "$PWD/.r30cy-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cy/build.py "$tmp/fixtures"
python3 -B r30cy/window.py "$tmp/fixtures"
for f in r30cy/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cy/test.py "$tmp/components.json"
cmp r30cy/components.json "$tmp/components.json"
echo "R30-C-Y native joining and bounded contextual glyph/anchor subgate PASS; full text gate open"
