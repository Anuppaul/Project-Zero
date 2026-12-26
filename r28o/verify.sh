#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28o-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28o/SOURCE-SHA256SUMS
(cd r28o && sha256sum -c SHA256SUMS)
python3 -B r28o/layout.py "$tmp"
cmp r28o/dbes-host-overlay-admit "$tmp/dbes-host-overlay-admit"
cmp r28o/dbes-host-overlay-admit.hex "$tmp/dbes-host-overlay-admit.hex"
for n in artifact native host loader; do
 python3 -B "r28o/test_$n.py" "$tmp/$n-cases.csv"
 cmp "r28o/$n-cases.csv" "$tmp/$n-cases.csv"
done
if [ "$#" -eq 0 ]; then
 ./r28n/verify.sh > "$tmp/r28n-replay.txt"
 cmp r28o/r28n-replay.txt "$tmp/r28n-replay.txt"
else
 [ "$#" -eq 1 ] && [ "$1" = '--new-only' ]
fi
echo 'R28-O native source admission and exact optional host handoff reproduced; public lab only.'
