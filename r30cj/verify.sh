#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cj/SOURCE-SHA256SUMS
(cd r30cj && sha256sum -c SHA256SUMS)
sh r30ci/verify.sh
tmp=$(mktemp -d "$PWD/.r30cj-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cj/build.py "$tmp/fixtures"
python3 -B r30cj/window.py "$tmp/fixtures"
for f in r30cj/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cj/test.py "$tmp/components.json"
python3 -B r30cj/gui_test.py "$tmp/gui.json" "$tmp/preview.png"
for f in components.json gui.json preview.png; do cmp "r30cj/$f" "$tmp/$f"; done
echo "R30-C-J actual native word-aware Xorg editing lab subgate PASS; full text gate open"
