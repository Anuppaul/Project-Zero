#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28h-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28h/SOURCE-SHA256SUMS
(cd r28h && sha256sum -c SHA256SUMS)
python3 r28h/layout.py "$tmp"
cmp r28h/dbes-transition-11 "$tmp/dbes-transition-11"
cmp r28h/dbes-transition-11.hex "$tmp/dbes-transition-11.hex"
python3 r28h/test_artifacts.py
python3 r28h/test.py "$tmp/cases.csv"
cmp r28h/cases.csv "$tmp/cases.csv"
echo 'R28-H native authenticated 1.1 lab domain reproduced; no production signing authority.'
