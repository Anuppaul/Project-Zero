#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cg/SOURCE-SHA256SUMS
(cd r30cg && sha256sum -c SHA256SUMS)
sh r30cf/verify.sh
tmp=$(mktemp -d "$PWD/.r30cg-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cg/build.py "$tmp/fixtures"
python3 -B r30cg/window.py "$tmp/fixtures"
for f in r30cg/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cg/test.py "$tmp/components.json"
python3 -B r30cg/gui_test.py "$tmp/gui.json" "$tmp/preview.png"
for f in components.json gui.json preview.png; do cmp "r30cg/$f" "$tmp/$f"; done
echo "R30-C-G actual native multiline Xorg editing lab subgate PASS; full text gate open"
