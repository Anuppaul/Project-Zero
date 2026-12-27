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
tmp=$(mktemp -d "$PWD/.r28br-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28br/SOURCE-SHA256SUMS
(cd r28br && sha256sum -c SHA256SUMS)
python3 -B r28br/test.py "$tmp/tests.txt"
cmp r28br/tests.txt "$tmp/tests.txt"
if [ -n "$wheels" ]; then
 ./r28br/replay.sh "$wheels" "$certifi" > "$tmp/replay.txt"
 cmp r28br/replay.txt "$tmp/replay.txt"
fi
if [ "$prior" -eq 1 ]; then
 ./r28bq/verify.sh > "$tmp/prior.txt"
 cmp r28bq/verify.txt "$tmp/prior.txt"
fi
if [ -n "$wheels" ]; then
 echo 'R28-BR: 8 evidence groups and actual isolated candidate replay; 63 stdio cases; no external promotion.'
else
 echo 'R28-BR: 8 evidence groups; recorded candidate replay only; no external promotion.'
fi
if [ "$strict" -eq 1 ]; then exit 3; fi
