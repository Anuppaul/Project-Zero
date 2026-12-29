#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cf/SOURCE-SHA256SUMS
(cd r30cf && sha256sum -c SHA256SUMS)
sh r30ce/verify.sh
tmp=$(mktemp -d "$PWD/.r30cf-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cf/build.py "$tmp/fixtures"
python3 -B r30cf/demo.py "$tmp/fixtures"
for f in r30cf/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cf/test.py "$tmp/components.json" "$tmp/preview.png"
for f in components.json preview.png; do cmp "r30cf/$f" "$tmp/$f"; done
echo "R30-C-F native multiline offscreen lab subgate PASS; full text gate open"
