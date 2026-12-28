#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28ca-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ca/SOURCE-SHA256SUMS
(cd r28ca && sha256sum -c SHA256SUMS)
python3 -B r28ca/layout.py "$tmp"
cmp r28ca/dbes-resource-guard "$tmp/dbes-resource-guard"
cmp r28ca/dbes-resource-guard.hex "$tmp/dbes-resource-guard.hex"
python3 -B r28ca/audit.py > "$tmp/tests.txt"
cmp r28ca/tests.txt "$tmp/tests.txt"
./r28ca/replay.sh "$tmp/live.json"
python3 -B r28ca/audit.py "$tmp/live.json"
echo 'R28-CA: literal 27980-byte fixed native resource guard; 15 actual case groups, 10 evidence groups; production NOT_ACCEPTED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
