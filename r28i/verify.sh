#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28i-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28i/SOURCE-SHA256SUMS
(cd r28i && sha256sum -c SHA256SUMS)
python3 -B r28i/layout.py "$tmp"
cmp r28i/dbes-author-active "$tmp/dbes-author-active"
cmp r28i/dbes-author-active.hex "$tmp/dbes-author-active.hex"
python3 -B r28i/test_artifacts.py
python3 -B r28i/test_native.py "$tmp/cases.csv"
cmp r28i/cases.csv "$tmp/cases.csv"
python3 -B r28i/test_host.py "$tmp/host-cases.csv"
cmp r28i/host-cases.csv "$tmp/host-cases.csv"
echo 'R28-I authenticated active author admission reproduced; laboratory only.'
