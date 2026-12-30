#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
unset PYTHONOPTIMIZE
sha256sum -c r30dd/SHA256SUMS
sh r30dc/verify.sh
tmp=$(mktemp -d "$PWD/.r30dd.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30dd/build.py "$tmp/new"
diff -qr r30dd/fixtures "$tmp/new"
python3 -B r30dd/audit.py "$tmp/new" > "$tmp/inventory.txt"
cmp r30dd/inventory.txt "$tmp/inventory.txt"
python3 -B r30dd/test.py "$tmp/new"
python3 -B r30dd/gui_test.py "$tmp/new" "$tmp/preview.png"
cmp r30dd/preview.png "$tmp/preview.png"
