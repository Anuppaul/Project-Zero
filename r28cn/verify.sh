#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28cn-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28cn/SOURCE-SHA256SUMS
(cd r28cn && sha256sum -c SHA256SUMS)
python3 -B r28cn/derive.py "$tmp"
cmp r28cn/layout.py "$tmp/layout.py"
python3 -B "$tmp/layout.py" "$tmp"
cmp r28cn/dbes-compatible-release-bootstrap "$tmp/dbes-compatible-release-bootstrap"
cmp r28cn/dbes-compatible-release-bootstrap.hex "$tmp/dbes-compatible-release-bootstrap.hex"
python3 -B r28cn/audit.py
./r28cn/replay.sh "$tmp/live.json"
python3 -B r28cn/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
