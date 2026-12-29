#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30ca/SOURCE-SHA256SUMS
(cd r30ca && sha256sum -c SHA256SUMS)
sh r30c/verify.sh
tmp=$(mktemp -d "$PWD/.r30ca-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30ca/build.py "$tmp/fixtures"
python3 -B r30ca/window.py "$tmp/fixtures"
for f in r30ca/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30ca/test.py "$tmp/components.json"
python3 -B r30ca/gui_test.py "$tmp/gui.json" "$tmp/preview.png"
for f in components.json gui.json preview.png; do cmp "r30ca/$f" "$tmp/$f"; done
echo "R30-C-A native keyboard and Xorg clipboard lab subgate PASS; full text gate open"
