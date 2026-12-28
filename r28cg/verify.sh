#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28cg-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28cg/SOURCE-SHA256SUMS
(cd r28cg && sha256sum -c SHA256SUMS)
python3 -B r28cg/quarantine.py "$tmp"
cmp r28cg/dbes-receipt-quarantine "$tmp/dbes-receipt-quarantine"
cmp r28cg/dbes-receipt-quarantine.hex "$tmp/dbes-receipt-quarantine.hex"
python3 -B r28cg/derive.py "$tmp"
cmp r28cg/confirm_layout.py "$tmp/confirm_layout.py"
python3 -B "$tmp/confirm_layout.py" "$tmp"
cmp r28cg/dbes-receipt-confirm "$tmp/dbes-receipt-confirm"
cmp r28cg/dbes-receipt-confirm.hex "$tmp/dbes-receipt-confirm.hex"
python3 -B r28cg/audit.py
./r28cg/replay.sh "$tmp/live.json"
python3 -B r28cg/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
