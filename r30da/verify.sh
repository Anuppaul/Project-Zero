#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30da/SOURCE-SHA256SUMS
(cd r30da && sha256sum -c SHA256SUMS)
sh r30cy/verify.sh
tmp=$(mktemp -d "$PWD/.r30da-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30da/build.py "$tmp/fixtures"
python3 -B r30da/window.py "$tmp/fixtures"
for f in r30da/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30da/test.py "$tmp/components.json"
cmp r30da/components.json "$tmp/components.json"
echo 'R30-D-A native control state and rounded painting subgate PASS; full widget gate open'
