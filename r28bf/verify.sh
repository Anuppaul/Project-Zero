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
tmp=$(mktemp -d "$PWD/.r28bf-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bf/SOURCE-SHA256SUMS
(cd r28bf && sha256sum -c SHA256SUMS)
python3 -B r28bf/layout.py "$tmp/fixtures"
for f in r28bf/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28bf/test.py "$tmp/fixtures/workflow-coordinator.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28bf/xorg_test.py r28an/fixtures/leased-publisher.elf "$tmp/fixtures/workflow-coordinator.elf" "$tmp/xorg.txt"
python3 -B r28bf/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28bf/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28be/verify.sh > "$tmp/prior.txt"
 cmp r28be/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BF: 18 native sealed workflow coordination groups, 4 actual private Xorg groups, 6 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
