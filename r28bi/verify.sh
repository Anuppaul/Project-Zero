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
tmp=$(mktemp -d "$PWD/.r28bi-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bi/SOURCE-SHA256SUMS
(cd r28bi && sha256sum -c SHA256SUMS)
python3 -B r28bi/layout.py "$tmp/fixtures"
for f in r28bi/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28bi/test.py "$tmp/fixtures/desktop-session.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28bi/xorg_test.py "$tmp/fixtures/desktop-session.elf" "$tmp/xorg.txt"
python3 -B r28bi/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28bi/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28bh/verify.sh > "$tmp/prior.txt"
 cmp r28bh/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BI: 17 native desktop session groups, 5 actual private Xorg groups, 6 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
