#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30ce/SOURCE-SHA256SUMS
(cd r30ce && sha256sum -c SHA256SUMS)
sh r30cd/verify.sh
tmp=$(mktemp -d "$PWD/.r30ce-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30ce/build.py "$tmp/fixtures"
python3 -B r30ce/window.py "$tmp/fixtures"
for f in r30ce/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30ce/test.py "$tmp/components.json"
python3 -B r30ce/gui_test.py "$tmp/gui.json" "$tmp/preview.png"
for f in components.json gui.json preview.png; do cmp "r30ce/$f" "$tmp/$f"; done
echo "R30-C-E actual authenticated Xorg shaped Bengali editing lab subgate PASS; full text gate open"
