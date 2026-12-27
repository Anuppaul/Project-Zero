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
tmp=$(mktemp -d "$PWD/.r28bj-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bj/SOURCE-SHA256SUMS
(cd r28bj && sha256sum -c SHA256SUMS)
unshare -Urn python3 -B r28bj/test.py "$tmp/tests.txt"
cmp r28bj/tests.txt "$tmp/tests.txt"
if [ "$prior" -eq 1 ]; then
 ./r28bi/verify.sh > "$tmp/prior.txt"
 cmp r28bi/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BJ: 12 owner authorization/packet groups including 2 actual private Xorg; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
