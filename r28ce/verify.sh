#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28ce-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ce/SOURCE-SHA256SUMS
(cd r28ce && sha256sum -c SHA256SUMS)
python3 -B r28ce/derive.py "$tmp"
cmp r28ce/layout.py "$tmp/layout.py"
python3 -B "$tmp/layout.py" "$tmp"
cmp r28ce/dbes-receipt-publish "$tmp/dbes-receipt-publish"
cmp r28ce/dbes-receipt-publish.hex "$tmp/dbes-receipt-publish.hex"
python3 -B r28ce/audit.py
./r28ce/replay.sh "$tmp/live.json"
python3 -B r28ce/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
