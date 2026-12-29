#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cn/SOURCE-SHA256SUMS
(cd r30cn && sha256sum -c SHA256SUMS)
sh r30cm/verify.sh
tmp=$(mktemp -d "$PWD/.r30cn-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cn/build.py "$tmp/fixtures"
python3 -B r30cn/window.py "$tmp/fixtures"
for f in r30cn/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cn/test.py "$tmp/components.json"
python3 -B r30cn/transaction_test.py "$tmp/transactions.json"
python3 -B r30cn/gui_test.py "$tmp/gui.json" "$tmp/preview.png"
for f in components.json transactions.json gui.json preview.png; do cmp "r30cn/$f" "$tmp/$f"; done
echo "R30-C-N default Unicode line-break differential qualification and Xorg lab subgate PASS; full text gate open"
