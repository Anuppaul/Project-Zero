#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
unset PYTHONOPTIMIZE
sha256sum -c r30gk/SHA256SUMS
sh r30f/verify.sh
tmp=$(mktemp -d "$PWD/.r30gk.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30gk/build.py "$tmp/new"
diff -qr r30gk/fixtures "$tmp/new"
python3 -B r30gk/audit.py "$tmp/new" >"$tmp/inventory.txt"
cmp r30gk/inventory.txt "$tmp/inventory.txt"
python3 -B r30gk/test.py "$tmp/new" "$tmp/paint.png"
cmp r30gk/paint.png "$tmp/paint.png"
timeout 30 python3 -B r30gk/network_test.py "$tmp/new"
timeout 25 python3 -B r30gk/gui_test.py "$tmp/new" "$tmp/motion.png"
cmp r30gk/motion.png "$tmp/motion.png"
echo "PASS R30-G through K lab profiles, catalog prefix and five reproducible consumers"
