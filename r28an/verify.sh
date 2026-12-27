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
tmp=$(mktemp -d "$PWD/.r28an-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28an/SOURCE-SHA256SUMS
(cd r28an && sha256sum -c SHA256SUMS)
python3 -B r28an/layout.py "$tmp/fixtures"
for f in r28an/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28an/test.py "$tmp/fixtures/leased-publisher.elf" "$tmp/fixtures/leased-recover.elf" "$tmp/fixtures/leased-inventory.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28an/xorg_test.py "$tmp/fixtures/leased-publisher.elf" "$tmp/fixtures/leased-recover.elf" "$tmp/fixtures/leased-inventory.elf" "$tmp/xorg.txt"
python3 -B r28an/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28an/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28am/verify.sh > "$tmp/prior.txt"
 cmp r28am/verify.txt "$tmp/prior.txt"
fi
echo 'R28-AN: 25 lease groups, 4 actual private Xorg groups, 14 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
