#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
prior=1
strict=0
wheels=
certifi=
while [ "$#" -gt 0 ]; do
 case "$1" in
 --new-only) prior=0 ;;
 --require-external) strict=1 ;;
 --wheels) shift; [ "$#" -gt 0 ] || exit 1; wheels=$1 ;;
 --certifi) shift; [ "$#" -gt 0 ] || exit 1; certifi=$1 ;;
 *) exit 1 ;;
 esac
 shift
done
if [ -n "$wheels" ]; then [ -n "$certifi" ] || exit 1; else [ -z "$certifi" ] || exit 1; fi
tmp=$(mktemp -d "$PWD/.r28bs-b-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bs-b/SOURCE-SHA256SUMS
(cd r28bs-b && sha256sum -c SHA256SUMS)
python3 -B r28bs-b/test.py "$tmp/tests.txt"
cmp r28bs-b/tests.txt "$tmp/tests.txt"
if [ -n "$wheels" ]; then
 ./r28bs-b/replay.sh "$wheels" "$certifi" > "$tmp/replay.txt"
 cmp r28bs-b/replay.txt "$tmp/replay.txt"
fi
if [ "$prior" -eq 1 ]; then
 ./r28bs-a/verify.sh > "$tmp/prior.txt"
 cmp r28bs-a/verify.txt "$tmp/prior.txt"
fi
if [ -n "$wheels" ]; then
 echo 'R28-BS-B: 4 evidence groups; 224 actual local synthetic cases; no external gate promotion.'
else
 echo 'R28-BS-B: 4 evidence groups; recorded 224 synthetic cases; no external gate promotion.'
fi
if [ "$strict" -eq 1 ]; then exit 3; fi
