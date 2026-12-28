#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 2 ]
tmp=$(mktemp -d "$PWD/.r28bv-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bv/SOURCE-SHA256SUMS
(cd r28bv && sha256sum -c SHA256SUMS)
python3 -B r28bv/test.py > "$tmp/tests.txt"
cmp r28bv/tests.txt "$tmp/tests.txt"
./r28bu/verify.sh "$1" "$2" > "$tmp/prior.txt"
cmp r28bu/verify.txt "$tmp/prior.txt"
echo 'R28-BV: 27 gates preserved; 14 evidence groups; actual backup-only replay; production NOT_ACCEPTED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
