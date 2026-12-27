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
tmp=$(mktemp -d "$PWD/.r28bd-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bd/SOURCE-SHA256SUMS
(cd r28bd && sha256sum -c SHA256SUMS)
python3 -B r28bd/layout.py "$tmp/fixtures"
for f in r28bd/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28bd/test.py "$tmp/fixtures/stored-supervised-resync.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28bd/xorg_test.py r28an/fixtures/leased-publisher.elf "$tmp/fixtures/stored-supervised-resync.elf" "$tmp/xorg.txt"
python3 -B r28bd/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28bd/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28bc/verify.sh > "$tmp/prior.txt"
 cmp r28bc/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BD: 23 native guarded stored supervised resync groups, 4 actual private Xorg groups, 6 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
