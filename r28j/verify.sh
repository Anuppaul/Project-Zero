#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28j-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28j/SOURCE-SHA256SUMS
(cd r28j && sha256sum -c SHA256SUMS)
python3 -B r28j/layout.py "$tmp"
cmp r28j/dbes-author-lease "$tmp/dbes-author-lease"
cmp r28j/dbes-author-lease.hex "$tmp/dbes-author-lease.hex"
python3 -B r28j/test_artifacts.py
python3 -B r28j/test_native.py "$tmp/cases.csv"
cmp r28j/cases.csv "$tmp/cases.csv"
python3 -B r28j/test_host.py "$tmp/host-cases.csv"
cmp r28j/host-cases.csv "$tmp/host-cases.csv"
echo 'R28-J operation-lifetime native and host leases reproduced; laboratory only.'
