#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30a/SOURCE-SHA256SUMS
(cd r30a && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r30a-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30a/build.py "$tmp/fixtures"
python3 -B r30a/demo.py "$tmp/fixtures"
for f in r30a/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30a/test.py "$tmp/observed.json"
cmp r30a/observation.json "$tmp/observed.json"
echo "R30-A native graphics candidate verified"
