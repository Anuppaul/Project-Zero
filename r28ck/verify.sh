#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28ck-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ck/SOURCE-SHA256SUMS
(cd r28ck && sha256sum -c SHA256SUMS)
python3 -B r28ck/layout.py "$tmp"
cmp r28ck/dbes-recovery-state "$tmp/dbes-recovery-state"
cmp r28ck/dbes-recovery-state.hex "$tmp/dbes-recovery-state.hex"
python3 -B r28ck/audit.py
./r28ck/replay.sh "$tmp/live.json"
python3 -B r28ck/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
