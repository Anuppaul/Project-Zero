#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28cd-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28cd/SOURCE-SHA256SUMS
(cd r28cd && sha256sum -c SHA256SUMS)
python3 -B r28cd/worker.py "$tmp"
cmp r28cd/dbes-lab-worker "$tmp/dbes-lab-worker"
cmp r28cd/dbes-lab-worker.hex "$tmp/dbes-lab-worker.hex"
python3 -B r28cd/derive.py "$tmp"
cmp r28cd/supervisor_layout.py "$tmp/supervisor_layout.py"
python3 -B "$tmp/supervisor_layout.py" "$tmp"
cmp r28cd/dbes-lab-supervisor "$tmp/dbes-lab-supervisor"
cmp r28cd/dbes-lab-supervisor.hex "$tmp/dbes-lab-supervisor.hex"
python3 -B r28cd/audit.py
./r28cd/replay.sh "$tmp/live.json"
python3 -B r28cd/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
