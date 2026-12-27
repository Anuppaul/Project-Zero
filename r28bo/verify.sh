#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
prior=1
strict=0
wheel=
verifier=
while [ "$#" -gt 0 ]; do
 case "$1" in
 --new-only) prior=0 ;;
 --require-external) strict=1 ;;
 --wheel) shift; [ "$#" -gt 0 ] || exit 1; wheel=$1 ;;
 --verifier-python) shift; [ "$#" -gt 0 ] || exit 1; verifier=$1 ;;
 *) echo "Unknown option" >&2; exit 1 ;;
 esac
 shift
done
if [ -n "$wheel" ]; then [ -n "$verifier" ] || exit 1; else [ -z "$verifier" ] || exit 1; fi
tmp=$(mktemp -d "$PWD/.r28bo-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bo/SOURCE-SHA256SUMS
(cd r28bo && sha256sum -c SHA256SUMS)
if [ -n "$wheel" ]; then
 "$verifier" -B r28bo/test.py "$tmp/tests.txt" "$wheel"
 cmp r28bo/tests-online.txt "$tmp/tests.txt"
else
 python3 -B r28bo/test.py "$tmp/tests.txt"
 cmp r28bo/tests.txt "$tmp/tests.txt"
fi
if [ "$prior" -eq 1 ]; then
 ./r28bn/verify.sh > "$tmp/prior.txt"
 cmp r28bn/verify.txt "$tmp/prior.txt"
fi
if [ -n "$wheel" ]; then
 echo 'R28-BO: 8 groups including real online publisher verification; no external acceptance promotion.'
else
 echo 'R28-BO: 4 offline groups; recorded publisher evidence only; no external acceptance promotion.'
fi
if [ "$strict" -eq 1 ]; then exit 3; fi
