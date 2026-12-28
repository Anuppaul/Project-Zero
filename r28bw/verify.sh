#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 2 ]
tmp=$(mktemp -d "$PWD/.r28bw-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bw/SOURCE-SHA256SUMS
(cd r28bw && sha256sum -c SHA256SUMS)
python3 -B r28bv/test.py > "$tmp/prior.txt"
cmp r28bv/tests.txt "$tmp/prior.txt"
./r28bw/replay.sh "$1" "$2"
echo 'R28-BW: 29 packages, 47 edges, 973 files, 15 inventory groups; production NOT_ACCEPTED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
