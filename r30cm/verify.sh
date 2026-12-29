#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cm/SOURCE-SHA256SUMS
(cd r30cm && sha256sum -c SHA256SUMS)
sh r30cl/verify.sh
tmp=$(mktemp -d "$PWD/.r30cm-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cm/build.py "$tmp/fixtures"
python3 -B r30cm/window.py "$tmp/fixtures"
for f in r30cm/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cm/test.py "$tmp/components.json"
python3 -B r30cm/transaction_test.py "$tmp/transactions.json"
python3 -B r30cm/gui_test.py "$tmp/gui.json" "$tmp/preview.png"
for f in components.json transactions.json gui.json preview.png; do cmp "r30cm/$f" "$tmp/$f"; done
echo "R30-C-M full official Unicode tailored line-break suite and Xorg lab subgate PASS; full text gate open"
