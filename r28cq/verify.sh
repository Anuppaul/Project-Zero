#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
case "${1-}" in ''|--require-production) ;; *) exit 1;; esac
[ "$#" -le 1 ]
sha256sum -c r28cq/SOURCE-SHA256SUMS
(cd r28cq && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r28cq-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r28cq/test.py > "$tmp/live.txt"
cmp r28cq/tests.txt "$tmp/live.txt"
cat "$tmp/live.txt"
code=0
python3 -B r28co/matrix.py --require-production > "$tmp/matrix.json" || code=$?
[ "$code" -eq 3 ]
cmp r28co/acceptance.json "$tmp/matrix.json"
echo 'Prior production matrix unchanged; NOT_ACCEPTED.'
if [ "${1-}" = --require-production ]; then exit 3; fi
