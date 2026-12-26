#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28s-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28s/SOURCE-SHA256SUMS
(cd r28s && sha256sum -c SHA256SUMS)
python3 -B r28s/test.py "$tmp/work" "$tmp/report"
for n in author baseline-gui compatibility-gui gui; do cmp "r28s/$n.txt" "$tmp/report/$n.txt"; done
if [ "$#" -eq 0 ]; then
 ./r28r/verify.sh > "$tmp/r28r-replay.txt"
 cmp r28s/r28r-replay.txt "$tmp/r28r-replay.txt"
else
 [ "$#" -eq 1 ] && [ "$1" = "--new-only" ]
fi
echo 'R28-S native GUI keyboard, focus, mapping and close acceptance reproduced; frozen release unchanged; production/physical/hosted gates open.'
