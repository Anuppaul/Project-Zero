#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cu/SOURCE-SHA256SUMS
(cd r30cu && sha256sum -c SHA256SUMS)
sh r30ct/verify.sh
tmp=$(mktemp -d "$PWD/.r30cu-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cu/build.py "$tmp/fixtures"
python3 -B r30cu/window.py "$tmp/fixtures"
for f in r30cu/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cu/test.py "$tmp/components.json"
cmp r30cu/components.json "$tmp/components.json"
echo "R30-C-U BD16/N0 paired-bracket subgate PASS; full text gate open"
