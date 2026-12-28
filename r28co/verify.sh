#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
evidence=0
while [ "$#" -gt 0 ]; do
    case "$1" in
        --require-production) strict=1 ;;
        --evidence-only) evidence=1 ;;
        *) exit 1 ;;
    esac
    shift
done
tmp=$(mktemp -d "$PWD/.r28co-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28co/SOURCE-SHA256SUMS
(cd r28co && sha256sum -c SHA256SUMS)
python3 -B r28co/matrix.py > "$tmp/acceptance.json"
cmp r28co/acceptance.json "$tmp/acceptance.json"
python3 -B r28co/test.py
if [ "$evidence" -eq 0 ]; then
    python3 -B r28co/qualify.py "$tmp/live.json"
    python3 -B r28co/matrix.py --observation "$tmp/live.json" > "$tmp/fresh.json"
    echo 'Fresh CA..CN qualification and matrix validated; host capability observations may differ.'
else
    echo 'Stored evidence validation only; fresh replay evidence recorded in observation.json.'
fi
if [ "$strict" -eq 1 ]; then
    code=0
    python3 -B r28co/matrix.py --require-production > "$tmp/strict.json" || code=$?
    [ "$code" -eq 3 ]
    cmp r28co/acceptance.json "$tmp/strict.json"
    echo 'Production gate NOT_ACCEPTED; strict exit3.'
    exit 3
fi
