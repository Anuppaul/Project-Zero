#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
prior=1
strict=0
while [ "$#" -gt 0 ]; do
 case "$1" in
 --new-only) prior=0 ;;
 --require-external) strict=1 ;;
 *) exit 1 ;;
 esac
 shift
done
tmp=$(mktemp -d "$PWD/.r28bq-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bq/SOURCE-SHA256SUMS
(cd r28bq && sha256sum -c SHA256SUMS)
python3 -B r28bq/test.py "$tmp/tests.txt"
cmp r28bq/tests.txt "$tmp/tests.txt"
if [ "$prior" -eq 1 ]; then
 ./r28bp/verify.sh > "$tmp/prior.txt"
 cmp r28bp/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BQ: 8 captured evidence groups; 34 references, 20 alias groups; no external gate promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
