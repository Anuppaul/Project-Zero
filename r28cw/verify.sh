#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
sha256sum -c r28cw/SOURCE-SHA256SUMS
(cd r28cw && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r28cw-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
./r28cw/replay.sh "$tmp/live.json"
cmp r28cw/observation.json "$tmp/live.json"
echo "R28-CW: eight installed lifecycle configurations replayed exactly"
