#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cp/SOURCE-SHA256SUMS
(cd r30cp && sha256sum -c SHA256SUMS)
sh r30co/verify.sh
tmp=$(mktemp -d "$PWD/.r30cp-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cp/font_asset.py "$tmp/fixtures"
python3 -B r30cp/build.py "$tmp/fixtures"
python3 -B r30cp/window.py "$tmp/fixtures"
for f in r30cp/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cp/test.py "$tmp/components.json"
python3 -B r30cp/transaction_test.py "$tmp/transactions.json"
python3 -B r30cp/gui_test.py "$tmp/gui.json" "$tmp/preview.png"
for f in font.json components.json transactions.json gui.json preview.png; do cmp "r30cp/$f" "$tmp/$f"; done
echo "R30-C-P native Bengali-Latin fallback, pair kerning and Xorg lab subgate PASS; full text gate open"
