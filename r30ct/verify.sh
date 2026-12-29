#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30ct/SOURCE-SHA256SUMS
(cd r30ct && sha256sum -c SHA256SUMS)
sh r30cs/verify.sh
tmp=$(mktemp -d "$PWD/.r30ct-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30ct/build.py "$tmp/fixtures"
python3 -B r30ct/window.py "$tmp/fixtures"
for f in r30ct/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30ct/test.py "$tmp/components.json"
cmp r30ct/components.json "$tmp/components.json"
echo "R30-C-T W1-W7 weak-type subgate PASS; full text gate open"
