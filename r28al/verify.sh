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
tmp=$(mktemp -d "$PWD/.r28al-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28al/SOURCE-SHA256SUMS
(cd r28al && sha256sum -c SHA256SUMS)
python3 -B r28al/layout.py "$tmp/fixtures"
for f in r28al/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28al/test.py "$tmp/fixtures/inventory-classify.elf" "$tmp/fixtures/inventory-names.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28al/xorg_test.py "$tmp/fixtures/inventory-classify.elf" "$tmp/fixtures/inventory-names.elf" "$tmp/xorg.txt"
python3 -B r28al/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28al/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28ak/verify.sh > "$tmp/prior.txt"
 cmp r28ak/verify.txt "$tmp/prior.txt"
fi
echo 'R28-AL: 36 inventory/classification groups, 4 actual private Xorg groups, 10 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
