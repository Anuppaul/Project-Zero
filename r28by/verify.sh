#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28by-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28by/SOURCE-SHA256SUMS
(cd r28by && sha256sum -c SHA256SUMS)
python3 -B r28by/test.py > "$tmp/tests.txt"
cmp r28by/tests.txt "$tmp/tests.txt"
echo 'R28-BY: 18 actual native operations, 126 wire cases, 321 native live samples, 11 evidence groups; production NOT_ACCEPTED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
