#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cw/SOURCE-SHA256SUMS
(cd r30cw && sha256sum -c SHA256SUMS)
sh r30cv/verify.sh
tmp=$(mktemp -d "$PWD/.r30cw-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cw/build.py "$tmp/fixtures"
python3 -B r30cw/window.py "$tmp/fixtures"
for f in r30cw/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cw/test.py "$tmp/components.json"
cmp r30cw/components.json "$tmp/components.json"
echo "R30-C-W arbitrary-line L1 and L2 native subgate PASS; full text gate open"
