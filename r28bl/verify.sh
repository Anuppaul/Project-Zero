#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
prior=1
strict=0
for arg do
 case "$arg" in
 --new-only) prior=0 ;;
 --require-external) strict=1 ;;
 *) echo "Unknown option" >&2; exit 1 ;;
 esac
done
tmp=$(mktemp -d "$PWD/.r28bl-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bl/SOURCE-SHA256SUMS
(cd r28bl && sha256sum -c SHA256SUMS)
unshare -Urn python3 -B r28bl/test.py "$tmp/tests.txt"
cmp r28bl/tests.txt "$tmp/tests.txt"
if [ "$prior" -eq 1 ]; then
 ./r28bk/verify.sh > "$tmp/prior.txt"
 cmp r28bk/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BL: 11 independent evidence audit groups; 27 historical gate dispositions retained; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
