#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
case "${1:-}" in
 ""|--require-external) ;;
 *) echo 'Unknown option' >&2; exit 1 ;;
esac
sha256sum -c r28ac/SOURCE-SHA256SUMS
(cd r28ac && sha256sum -c SHA256SUMS)
python3 -B r28ac/test.py
tmp=$(mktemp -d "$PWD/.r28ac-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
./r28ab/verify.sh --new-only > "$tmp/ab.txt"
cmp r28ab/verify.txt "$tmp/ab.txt"
echo 'R28-AC current-host diagnostic verified; external acceptance BLOCKED, no new acceptance groups.'
if [ "${1:-}" = --require-external ]; then exit 3; fi
