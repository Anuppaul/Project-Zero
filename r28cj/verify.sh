#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28cj-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28cj/SOURCE-SHA256SUMS
(cd r28cj && sha256sum -c SHA256SUMS)
python3 -B r28cj/derive.py "$tmp"
for n in guardian_layout quarantine_layout confirm_layout; do
    cmp "r28cj/$n.py" "$tmp/$n.py"
    python3 -B "$tmp/$n.py" "$tmp"
done
for n in dbes-marked-lifecycle-guardian dbes-lab-marked-lifecycle-guardian dbes-marked-receipt-quarantine dbes-marked-receipt-confirm; do
    cmp "r28cj/$n" "$tmp/$n"
    cmp "r28cj/$n.hex" "$tmp/$n.hex"
done
python3 -B r28cj/audit.py
./r28cj/replay.sh "$tmp/live.json"
python3 -B r28cj/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
