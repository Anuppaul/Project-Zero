#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30cq/SOURCE-SHA256SUMS
(cd r30cq && sha256sum -c SHA256SUMS)
sh r30cp/verify.sh
tmp=$(mktemp -d "$PWD/.r30cq-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30cq/build.py "$tmp/fixtures"
python3 -B r30cq/window.py "$tmp/fixtures"
for f in r30cq/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30cq/test.py "$tmp/components.json"
cmp r30cq/components.json "$tmp/components.json"
echo "R30-C-Q native bidi properties and P2/P3 paragraph subgate PASS; full text gate open"
