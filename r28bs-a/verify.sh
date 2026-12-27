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
tmp=$(mktemp -d "$PWD/.r28bs-a-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bs-a/SOURCE-SHA256SUMS
(cd r28bs-a && sha256sum -c SHA256SUMS)
python3 -B r28bs-a/test.py "$tmp/tests.txt"
cmp r28bs-a/tests.txt "$tmp/tests.txt"
if [ "$prior" -eq 1 ]; then
 ./r28br/verify.sh > "$tmp/prior.txt"
 cmp r28br/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BS-A: 8 offline historical reconciliation groups; no fresh OSV query or external gate promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
