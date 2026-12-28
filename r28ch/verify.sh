#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28ch-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ch/SOURCE-SHA256SUMS
(cd r28ch && sha256sum -c SHA256SUMS)
python3 -B r28ch/derive.py "$tmp"
for kind in writer quarantine confirm; do
    cmp "r28ch/${kind}_layout.py" "$tmp/${kind}_layout.py"
    python3 -B "$tmp/${kind}_layout.py" "$tmp"
done
for name in dbes-leased-supervised-publish dbes-leased-receipt-quarantine dbes-leased-receipt-confirm; do
    cmp "r28ch/$name" "$tmp/$name"
    cmp "r28ch/$name.hex" "$tmp/$name.hex"
done
python3 -B r28ch/audit.py
./r28ch/replay.sh "$tmp/live.json"
python3 -B r28ch/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
