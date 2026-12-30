#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
unset PYTHONOPTIMIZE
sha256sum -c r30dc/SHA256SUMS
sh r30db/verify.sh
tmp=$(mktemp -d "$PWD/.r30dc.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30dc/build.py "$tmp/new"
diff -qr r30dc/fixtures "$tmp/new"
python3 -B r30dc/audit.py "$tmp/new" > "$tmp/inventory.txt"
cmp r30dc/inventory.txt "$tmp/inventory.txt"
python3 -B r30dc/test.py "$tmp/new"
python3 -B r30dc/gui_test.py "$tmp/new" "$tmp/preview.png"
cmp r30dc/preview.png "$tmp/preview.png"
