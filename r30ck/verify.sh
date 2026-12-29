#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30ck/SOURCE-SHA256SUMS
(cd r30ck && sha256sum -c SHA256SUMS)
sh r30cj/verify.sh
tmp=$(mktemp -d "$PWD/.r30ck-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30ck/build.py "$tmp/fixtures"
python3 -B r30ck/window.py "$tmp/fixtures"
for f in r30ck/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30ck/test.py "$tmp/components.json"
python3 -B r30ck/transaction_test.py "$tmp/transactions.json"
python3 -B r30ck/gui_test.py "$tmp/gui.json" "$tmp/preview.png"
for f in components.json transactions.json gui.json preview.png; do cmp "r30ck/$f" "$tmp/$f"; done
echo "R30-C-K expanded native line-breaking and Xorg lab subgate PASS; full text gate open"
