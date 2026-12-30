#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
unset PYTHONOPTIMIZE
sha256sum -c r30f/SHA256SUMS
sh r30e/verify.sh
tmp=$(mktemp -d "$PWD/.r30f.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30f/build.py "$tmp/new"
diff -qr r30f/fixtures "$tmp/new"
python3 -B r30f/audit.py "$tmp/new" > "$tmp/inventory.txt"
cmp r30f/inventory.txt "$tmp/inventory.txt"
python3 -B r30f/test.py "$tmp/new"
python3 -B r30f/gui_test.py "$tmp/new" "$tmp/preview.png" "$tmp/compact.png"
cmp r30f/preview.png "$tmp/preview.png"
cmp r30f/compact.png "$tmp/compact.png"
