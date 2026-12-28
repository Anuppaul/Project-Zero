#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 0 ]
tmp=$(mktemp -d "$PWD/.r28ci-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ci/SOURCE-SHA256SUMS
(cd r28ci && sha256sum -c SHA256SUMS)
python3 -B r28ci/lab_worker.py "$tmp"
python3 -B r28ci/layout.py "$tmp"
for n in dbes-lifecycle-guardian dbes-lab-lifecycle-guardian dbes-lab-orphan-worker; do
    cmp "r28ci/$n" "$tmp/$n"
    cmp "r28ci/$n.hex" "$tmp/$n.hex"
done
python3 -B r28ci/audit.py
./r28ci/replay.sh "$tmp/live.json"
python3 -B r28ci/audit.py "$tmp/live.json"
if [ "$strict" -eq 1 ]; then exit 3; fi
