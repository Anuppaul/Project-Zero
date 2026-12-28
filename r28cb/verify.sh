#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28cb-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28cb/SOURCE-SHA256SUMS
(cd r28cb && sha256sum -c SHA256SUMS)
python3 -B r28cb/layout.py "$tmp"
cmp r28cb/dbes-resource-supervisor "$tmp/dbes-resource-supervisor"
cmp r28cb/dbes-resource-supervisor.hex "$tmp/dbes-resource-supervisor.hex"
python3 -B r28cb/audit.py
./r28cb/replay.sh "$tmp/live.json"
python3 -B r28cb/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
