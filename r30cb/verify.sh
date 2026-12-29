#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cb/SOURCE-SHA256SUMS
(cd r30cb && sha256sum -c SHA256SUMS)
sh r30ca/verify.sh
tmp=$(mktemp -d "$PWD/.r30cb-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cb/build.py "$tmp/fixtures"
python3 -B r30cb/window.py "$tmp/fixtures"
for f in r30cb/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cb/test.py "$tmp/components.json"
python3 -B r30cb/gui_test.py "$tmp/gui.json" "$tmp/preview.png"
for f in components.json gui.json preview.png; do cmp "r30cb/$f" "$tmp/$f"; done
echo "R30-C-B Unicode 15.1 grapheme and Xorg editing lab subgate PASS; full text gate open"
