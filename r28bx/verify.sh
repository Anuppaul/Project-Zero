#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28bx-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bx/SOURCE-SHA256SUMS
(cd r28bx && sha256sum -c SHA256SUMS)
python3 -B r28bx/test.py > "$tmp/tests.txt"
cmp r28bx/tests.txt "$tmp/tests.txt"
echo 'R28-BX: 3 actual historical runs, 189 wire cases, 9 sampled phases, 12 evidence groups; production NOT_ACCEPTED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
