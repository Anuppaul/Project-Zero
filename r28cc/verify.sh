#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28cc-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28cc/SOURCE-SHA256SUMS
(cd r28cc && sha256sum -c SHA256SUMS)
python3 -B r28cc/layout.py "$tmp"
cmp r28cc/dbes-receipt-verify "$tmp/dbes-receipt-verify"
cmp r28cc/dbes-receipt-verify.hex "$tmp/dbes-receipt-verify.hex"
python3 -B r28cc/audit.py
./r28cc/replay.sh "$tmp/live.json"
python3 -B r28cc/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
