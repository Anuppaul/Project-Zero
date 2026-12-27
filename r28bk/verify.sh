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
tmp=$(mktemp -d "$PWD/.r28bk-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bk/SOURCE-SHA256SUMS
(cd r28bk && sha256sum -c SHA256SUMS)
unshare -Urn python3 -B r28bk/test.py "$tmp/tests.txt"
cmp r28bk/tests.txt "$tmp/tests.txt"
if [ "$prior" -eq 1 ]; then
 ./r28bj/verify.sh > "$tmp/prior.txt"
 cmp r28bj/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BK: 9 signed review ledger groups including actual private Xorg candidate; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
