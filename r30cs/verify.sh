#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cs/SOURCE-SHA256SUMS
(cd r30cs && sha256sum -c SHA256SUMS)
sh r30cr/verify.sh
tmp=$(mktemp -d "$PWD/.r30cs-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cs/build.py "$tmp/fixtures"
python3 -B r30cs/window.py "$tmp/fixtures"
for f in r30cs/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cs/test.py "$tmp/components.json"
cmp r30cs/components.json "$tmp/components.json"
echo "R30-C-S X10 isolating run sequence subgate PASS; full text gate open"
