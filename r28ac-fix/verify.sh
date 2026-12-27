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
tmp=$(mktemp -d "$PWD/.r28ac-fix-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
sha256sum -c r28ac-fix/SOURCE-SHA256SUMS
(cd r28ac-fix && sha256sum -c SHA256SUMS)
python3 -B r28ac-fix/test.py "$tmp"
unshare -Urn python3 -B r28ac-fix/xorg_test.py "$tmp"
cmp r28ac-fix/parser-tests.txt "$tmp/parser-tests.txt"
cmp r28ac-fix/xorg-tests.txt "$tmp/xorg-tests.txt"
if [ "$prior" -eq 1 ]; then
 ./r28ac/verify.sh > "$tmp/ac.txt"
 if grep -q '^current host diagnostic exact$' "$tmp/ac.txt"; then
  cmp r28ac/verify.txt "$tmp/ac.txt"
 else
  echo 'Current host diagnostic differs; do not promote external gate.'
 fi
fi
echo 'R28-AC-FIX 26 correction/diagnostic groups reproduced; R28-AC external acceptance remains BLOCKED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
