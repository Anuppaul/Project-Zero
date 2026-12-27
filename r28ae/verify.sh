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
tmp=$(mktemp -d "$PWD/.r28ae-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ae/SOURCE-SHA256SUMS
(cd r28ae && sha256sum -c SHA256SUMS)
python3 -B r28ae/layout.py "$tmp/fixtures"
for f in r28ae/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28ae/test.py "$tmp/fixtures" "$tmp/tests.txt"
unshare -Urn python3 -B r28ae/xorg_test.py "$tmp/fixtures" "$tmp/xorg.txt"
python3 -B r28ae/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28ae/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28ad/verify.sh > "$tmp/prior.txt"
 cmp r28ad/verify.txt "$tmp/prior.txt"
fi
echo 'R28-AE: 21 sink/admission/inspection groups, 4 actual private Xorg groups, 14 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
