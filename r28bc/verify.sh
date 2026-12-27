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
tmp=$(mktemp -d "$PWD/.r28bc-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bc/SOURCE-SHA256SUMS
(cd r28bc && sha256sum -c SHA256SUMS)
python3 -B r28bc/layout.py "$tmp/fixtures"
for f in r28bc/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28bc/test.py "$tmp/fixtures/stored-supervised-resync-inspect.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28bc/xorg_test.py r28an/fixtures/leased-publisher.elf "$tmp/fixtures/stored-supervised-resync-inspect.elf" "$tmp/xorg.txt"
python3 -B r28bc/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28bc/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28bb/verify.sh > "$tmp/prior.txt"
 cmp r28bb/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BC: 18 native stored supervised resync inspection groups, 4 actual private Xorg groups, 6 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
