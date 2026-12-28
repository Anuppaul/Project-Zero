#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28cl-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28cl/SOURCE-SHA256SUMS
(cd r28cl && sha256sum -c SHA256SUMS)
python3 -B r28cl/layout.py "$tmp"
cmp r28cl/dbes-marked-release-candidate "$tmp/dbes-marked-release-candidate"
cmp r28cl/dbes-marked-release-candidate.hex "$tmp/dbes-marked-release-candidate.hex"
python3 -B r28cl/audit.py
./r28cl/replay.sh "$tmp/live.json"
python3 -B r28cl/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
