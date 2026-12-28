#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28cf-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28cf/SOURCE-SHA256SUMS
(cd r28cf && sha256sum -c SHA256SUMS)
python3 -B r28cf/layout.py "$tmp"
cmp r28cf/dbes-supervised-publish "$tmp/dbes-supervised-publish"
cmp r28cf/dbes-supervised-publish.hex "$tmp/dbes-supervised-publish.hex"
python3 -B r28cf/audit.py
./r28cf/replay.sh "$tmp/live.json"
python3 -B r28cf/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
