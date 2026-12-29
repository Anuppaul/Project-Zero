#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cl/SOURCE-SHA256SUMS
(cd r30cl && sha256sum -c SHA256SUMS)
sh r30ck/verify.sh
tmp=$(mktemp -d "$PWD/.r30cl-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cl/build.py "$tmp/fixtures"
python3 -B r30cl/window.py "$tmp/fixtures"
for f in r30cl/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cl/test.py "$tmp/components.json"
python3 -B r30cl/transaction_test.py "$tmp/transactions.json"
python3 -B r30cl/gui_test.py "$tmp/gui.json" "$tmp/preview.png"
for f in components.json transactions.json gui.json preview.png; do cmp "r30cl/$f" "$tmp/$f"; done
echo "R30-C-L contextual native line-break and Xorg lab subgate PASS; full text gate open"
