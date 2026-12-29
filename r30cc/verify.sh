#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cc/SOURCE-SHA256SUMS
(cd r30cc && sha256sum -c SHA256SUMS)
sh r30cb/verify.sh
tmp=$(mktemp -d "$PWD/.r30cc-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cc/font_data.py "$tmp/assets"
python3 -B r30cc/atlas.py "$tmp/assets"
cmp r30cc/fixtures/bengali.pzb "$tmp/assets/bengali.pzb"
cmp r30cc/fixtures/bengali.pzm "$tmp/assets/bengali.pzm"
for f in font-evidence.json atlas-evidence.json; do cmp "r30cc/$f" "$tmp/$f"; done
python3 -B r30cc/build.py "$tmp/fixtures"
python3 -B r30cc/demo.py "$tmp/fixtures"
for f in r30cc/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cc/test.py "$tmp/components.json" "$tmp/preview.png"
for f in components.json preview.png; do cmp "r30cc/$f" "$tmp/$f"; done
echo "R30-C-C bounded Bengali shaping and variable glyph raster lab subgate PASS; full text gate open"
