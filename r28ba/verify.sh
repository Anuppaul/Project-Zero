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
tmp=$(mktemp -d "$PWD/.r28ba-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ba/SOURCE-SHA256SUMS
(cd r28ba && sha256sum -c SHA256SUMS)
python3 -B r28ba/layout.py "$tmp/fixtures"
for f in r28ba/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28ba/test.py "$tmp/fixtures/supervised-resync-inspect.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28ba/xorg_test.py r28an/fixtures/leased-publisher.elf "$tmp/fixtures/supervised-resync-inspect.elf" "$tmp/xorg.txt"
python3 -B r28ba/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28ba/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28az/verify.sh > "$tmp/prior.txt"
 cmp r28az/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BA: 19 native supervised resync inspection groups, 4 actual private Xorg groups, 6 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
