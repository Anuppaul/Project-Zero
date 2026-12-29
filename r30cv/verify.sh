#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cv/SOURCE-SHA256SUMS
(cd r30cv && sha256sum -c SHA256SUMS)
sh r30cu/verify.sh
tmp=$(mktemp -d "$PWD/.r30cv-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cv/build.py "$tmp/fixtures"
python3 -B r30cv/window.py "$tmp/fixtures"
for f in r30cv/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cv/test.py "$tmp/components.json"
cmp r30cv/components.json "$tmp/components.json"
echo "R30-C-V N1/N2, I1/I2 and single-line L1 native level subgate PASS; full text gate open"
