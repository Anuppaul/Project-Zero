#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28bz-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bz/SOURCE-SHA256SUMS
(cd r28bz && sha256sum -c SHA256SUMS)
python3 -B r28bz/test.py > "$tmp/tests.txt"
cmp r28bz/tests.txt "$tmp/tests.txt"
./r28bz/replay.sh "$tmp/live.json"
python3 -B r28bz/test.py "$tmp/live.json"
echo 'R28-BZ: four actual resource/deadline refusals, four exact recoveries, 10 evidence groups; production NOT_ACCEPTED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
