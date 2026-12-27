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
tmp=$(mktemp -d "$PWD/.r28ag-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ag/SOURCE-SHA256SUMS
(cd r28ag && sha256sum -c SHA256SUMS)
python3 -B r28ag/layout.py "$tmp/fixtures"
for f in r28ag/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28ag/test.py "$tmp/fixtures/receipt-replay.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28ag/xorg_test.py "$tmp/fixtures/receipt-replay.elf" "$tmp/xorg.txt"
python3 -B r28ag/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28ag/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28af/verify.sh > "$tmp/prior.txt"
 cmp r28af/verify.txt "$tmp/prior.txt"
fi
echo 'R28-AG: 14 replay/descriptor groups, 3 actual private Xorg groups, 6 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
