#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
prior=1
strict=0
wheel=
while [ "$#" -gt 0 ]; do
 case "$1" in
 --new-only) prior=0 ;;
 --require-external) strict=1 ;;
 --wheel) shift; [ "$#" -gt 0 ] || exit 1; wheel=$1 ;;
 *) echo "Unknown option" >&2; exit 1 ;;
 esac
 shift
done
tmp=$(mktemp -d "$PWD/.r28bn-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bn/SOURCE-SHA256SUMS
(cd r28bn && sha256sum -c SHA256SUMS)
if [ -n "$wheel" ]; then
 python3 -B r28bn/test.py "$tmp/tests.txt" "$wheel"
 cmp r28bn/tests-wheel.txt "$tmp/tests.txt"
else
 python3 -B r28bn/test.py "$tmp/tests.txt"
 cmp r28bn/tests.txt "$tmp/tests.txt"
fi
if [ "$prior" -eq 1 ]; then
 ./r28bm/verify.sh > "$tmp/prior.txt"
 cmp r28bm/verify.txt "$tmp/prior.txt"
fi
if [ -n "$wheel" ]; then
 echo 'R28-BN: 8 groups including actual published wheel replay; no external acceptance promotion.'
else
 echo 'R28-BN: 7 offline groups; recorded wheel evidence only; no external acceptance promotion.'
fi
if [ "$strict" -eq 1 ]; then exit 3; fi
