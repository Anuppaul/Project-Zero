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
tmp=$(mktemp -d "$PWD/.r28ai-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ai/SOURCE-SHA256SUMS
(cd r28ai && sha256sum -c SHA256SUMS)
python3 -B r28ai/layout.py "$tmp/fixtures"
for f in r28ai/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28ai/test.py "$tmp/fixtures/bundle-publisher.elf" "$tmp/fixtures/bundle-inspect.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28ai/xorg_test.py "$tmp/fixtures/bundle-publisher.elf" "$tmp/fixtures/bundle-inspect.elf" "$tmp/xorg.txt"
python3 -B r28ai/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28ai/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28ah/verify.sh > "$tmp/prior.txt"
 cmp r28ah/verify.txt "$tmp/prior.txt"
fi
echo 'R28-AI: 27 publication/inspection groups, 4 actual private Xorg groups, 10 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
