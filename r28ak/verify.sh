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
tmp=$(mktemp -d "$PWD/.r28ak-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ak/SOURCE-SHA256SUMS
(cd r28ak && sha256sum -c SHA256SUMS)
python3 -B r28ak/layout.py "$tmp/fixtures"
for f in r28ak/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
unshare -Urn python3 -B r28ak/test.py "$tmp/fixtures/authority-publisher.elf" "$tmp/fixtures/authority-recover.elf" "$tmp/tests.txt"
unshare -Urn python3 -B r28ak/xorg_test.py "$tmp/fixtures/authority-publisher.elf" "$tmp/fixtures/authority-recover.elf" "$tmp/xorg.txt"
python3 -B r28ak/author_test.py "$tmp/fixtures" "$tmp/author-work" "$tmp/author.txt"
for n in tests xorg author; do cmp "r28ak/$n.txt" "$tmp/$n.txt"; done
if [ "$prior" -eq 1 ]; then
 ./r28aj/verify.sh > "$tmp/prior.txt"
 cmp r28aj/verify.txt "$tmp/prior.txt"
fi
echo 'R28-AK: 42 dual-authority groups, 4 actual private Xorg groups, 10 native-author groups; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
