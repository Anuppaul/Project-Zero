#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30ci/SOURCE-SHA256SUMS
(cd r30ci && sha256sum -c SHA256SUMS)
sh r30ch/verify.sh
tmp=$(mktemp -d "$PWD/.r30ci-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30ci/build.py "$tmp/fixtures"
python3 -B r30ci/test.py "$tmp/fixtures" "$tmp/components.json"
for f in r30ci/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
cmp r30ci/components.json "$tmp/components.json"
echo "R30-C-I expanded native catalog capacity lab subgate PASS; full SDK gates 1/14"
