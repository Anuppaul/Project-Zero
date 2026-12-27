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
tmp=$(mktemp -d "$PWD/.r28bg-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bg/SOURCE-SHA256SUMS
(cd r28bg && sha256sum -c SHA256SUMS)
python3 -B r28bg/layout.py "$tmp/fixtures"
for f in r28bg/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28bg/test.py "$tmp/fixtures/recovery-workflow.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28bg/xorg_test.py r28an/fixtures/leased-publisher.elf "$tmp/fixtures/recovery-workflow.elf" "$tmp/xorg.txt"
python3 -B r28bg/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28bg/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28bf/verify.sh > "$tmp/prior.txt"
 cmp r28bf/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BG: 20 native two-tier recovery workflow groups, 4 actual private Xorg groups, 6 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
