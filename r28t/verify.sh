#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28t-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28t/SOURCE-SHA256SUMS
(cd r28t && sha256sum -c SHA256SUMS)
python3 -B r28t/test.py "$tmp/work" "$tmp/report"
for n in author gui peer mouse-compatibility keyboard-compatibility; do cmp "r28t/$n.txt" "$tmp/report/$n.txt"; done
if [ "$#" -eq 0 ]; then
 ./r28s/verify.sh > "$tmp/r28s-replay.txt"
 cmp r28t/r28s-replay.txt "$tmp/r28s-replay.txt"
else
 [ "$#" -eq 1 ] && [ "$1" = "--new-only" ]
fi
echo 'R28-T native resize and display disconnect acceptance reproduced; frozen release unchanged; production/physical/hosted gates open.'
