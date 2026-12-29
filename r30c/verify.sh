#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30c/SOURCE-SHA256SUMS
(cd r30c && sha256sum -c SHA256SUMS)
sh r30b/verify.sh
tmp=$(mktemp -d "$PWD/.r30c-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30c/build.py "$tmp/fixtures"
python3 -B r30c/demo.py "$tmp/fixtures"
for f in r30c/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30c/test.py "$tmp/components.json"
cmp r30c/components.json "$tmp/components.json"
echo "R30-C bounded native scalar text and font subgate PASS; full text gate open"
