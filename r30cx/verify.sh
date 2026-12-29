#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cx/SOURCE-SHA256SUMS
(cd r30cx && sha256sum -c SHA256SUMS)
sh r30cw/verify.sh
tmp=$(mktemp -d "$PWD/.r30cx-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cx/build.py "$tmp/fixtures"
python3 -B r30cx/window.py "$tmp/fixtures"
for f in r30cx/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cx/test.py "$tmp/components.json"
cmp r30cx/components.json "$tmp/components.json"
echo "R30-C-X native bounded base-first marks and L4 mirror decision subgate PASS; full text gate open"
