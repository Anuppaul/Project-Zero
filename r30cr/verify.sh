#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cr/SOURCE-SHA256SUMS
(cd r30cr && sha256sum -c SHA256SUMS)
sh r30cq/verify.sh
tmp=$(mktemp -d "$PWD/.r30cr-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cr/build.py "$tmp/fixtures"
python3 -B r30cr/window.py "$tmp/fixtures"
for f in r30cr/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cr/test.py "$tmp/components.json"
cmp r30cr/components.json "$tmp/components.json"
echo "R30-C-R X1-X9 explicit bidi subgate PASS; full text gate open"
