#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
case "${1-}" in ''|--require-production) ;; *) exit 1;; esac
[ "$#" -le 1 ]
sha256sum -c r28cp/SOURCE-SHA256SUMS
(cd r28cp && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r28cp-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r28cp/test.py > "$tmp/live.txt"
cmp r28cp/tests.txt "$tmp/live.txt"
cat "$tmp/live.txt"
code=0
python3 -B r28co/matrix.py --require-production > "$tmp/matrix.json" || code=$?
[ "$code" -eq 3 ]
cmp r28co/acceptance.json "$tmp/matrix.json"
echo 'Prior acceptance matrix unchanged; production NOT_ACCEPTED.'
if [ "${1-}" = --require-production ]; then exit 3; fi
