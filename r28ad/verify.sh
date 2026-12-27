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
tmp=$(mktemp -d "$PWD/.r28ad-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ad/SOURCE-SHA256SUMS
(cd r28ad && sha256sum -c SHA256SUMS)
python3 -B r28ad/layout.py "$tmp/fixtures"
for n in short-probe.elf short-probe.pzs short-probe.hex; do cmp "r28ad/fixtures/$n" "$tmp/fixtures/$n"; done
unshare -Urn python3 -B r28ad/test.py r28w/fixtures/v7.elf "$tmp/fixtures/short-probe.elf" "$tmp/tests.txt"
cmp r28ad/tests.txt "$tmp/tests.txt"
if [ "$prior" -eq 1 ]; then
 ./r28ac-fix/verify.sh > "$tmp/prior.txt"
 cmp r28ac-fix/verify.txt "$tmp/prior.txt"
fi
echo 'R28-AD: 6 frozen sink groups and 10 test-only probe groups reproduced; no new external gate.'
if [ "$strict" -eq 1 ]; then exit 3; fi
