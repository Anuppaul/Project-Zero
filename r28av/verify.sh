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
tmp=$(mktemp -d "$PWD/.r28av-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28av/SOURCE-SHA256SUMS
(cd r28av && sha256sum -c SHA256SUMS)
python3 -B r28av/layout.py "$tmp/fixtures"
for f in r28av/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28av/test.py "$tmp/fixtures/envelope-inspect.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28av/xorg_test.py r28an/fixtures/leased-publisher.elf "$tmp/fixtures/envelope-inspect.elf" "$tmp/xorg.txt"
python3 -B r28av/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28av/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28au/verify.sh > "$tmp/prior.txt"
 cmp r28au/verify.txt "$tmp/prior.txt"
fi
echo 'R28-AV: 17 independent stored-envelope inspection groups, 4 actual private Xorg groups, 6 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
