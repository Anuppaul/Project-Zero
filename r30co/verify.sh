#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30co/SOURCE-SHA256SUMS
(cd r30co && sha256sum -c SHA256SUMS)
sh r30cn/verify.sh
tmp=$(mktemp -d "$PWD/.r30co-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30co/font_asset.py "$tmp/fixtures"
python3 -B r30co/build.py "$tmp/fixtures"
python3 -B r30co/window.py "$tmp/fixtures"
for f in r30co/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30co/test.py "$tmp/components.json"
python3 -B r30co/transaction_test.py "$tmp/transactions.json"
python3 -B r30co/gui_test.py "$tmp/gui.json" "$tmp/preview.png"
for f in font.json components.json transactions.json gui.json preview.png; do cmp "r30co/$f" "$tmp/$f"; done
echo "R30-C-O mixed native shaping and Xorg lab subgate PASS; full text gate open"
