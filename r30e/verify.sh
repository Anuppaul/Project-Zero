#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
unset PYTHONOPTIMIZE
sha256sum -c r30e/SHA256SUMS
sh r30dd/verify.sh
tmp=$(mktemp -d "$PWD/.r30e.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30e/build.py "$tmp/new"
diff -qr r30e/fixtures "$tmp/new"
python3 -B r30e/audit.py "$tmp/new" > "$tmp/inventory.txt"
cmp r30e/inventory.txt "$tmp/inventory.txt"
python3 -B r30e/test.py "$tmp/new"
python3 -B r30e/gui_test.py "$tmp/new" "$tmp/preview.png"
cmp r30e/preview.png "$tmp/preview.png"
