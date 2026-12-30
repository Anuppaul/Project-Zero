#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
unset PYTHONOPTIMIZE
sha256sum -c r30db/SHA256SUMS
(cd r30da && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r30db.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30da/build.py "$tmp/prior"
python3 -B r30da/window.py "$tmp/prior"
diff -qr r30da/fixtures "$tmp/prior"
python3 -B r30da/test.py "$tmp/components.json"
cmp r30da/components.json "$tmp/components.json"
python3 -B r30db/build.py "$tmp/new"
diff -qr r30db/fixtures "$tmp/new"
python3 -B r30db/audit.py "$tmp/new" > "$tmp/inventory.txt"
cmp r30db/inventory.txt "$tmp/inventory.txt"
python3 -B r30db/test.py "$tmp/new"
python3 -B r30db/gui_test.py "$tmp/new"
