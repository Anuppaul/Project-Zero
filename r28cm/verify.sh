#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28cm-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28cm/SOURCE-SHA256SUMS
(cd r28cm && sha256sum -c SHA256SUMS)
python3 -B r28cm/derive.py "$tmp"
for n in manager quarantine dispatcher; do
    cmp "r28cm/${n}_layout.py" "$tmp/${n}_layout.py"
    python3 -B "$tmp/${n}_layout.py" "$tmp"
done
for n in dbes-lifetime-release-manager dbes-active-release-dispatch dbes-release-intent-quarantine; do
    cmp "r28cm/$n" "$tmp/$n"
    cmp "r28cm/$n.hex" "$tmp/$n.hex"
done
python3 -B r28cm/audit.py
./r28cm/replay.sh "$tmp/live.json"
python3 -B r28cm/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
