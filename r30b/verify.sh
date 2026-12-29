#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r30b/SOURCE-SHA256SUMS
(cd r30b && sha256sum -c SHA256SUMS)
sh r30a/verify.sh
tmp=$(mktemp -d "$PWD/.r30b-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30b/build.py "$tmp/fixtures"
python3 -B r30b/window.py "$tmp/fixtures"
for f in r30b/fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 -B r30b/test.py "$tmp/components.json"
python3 -B r30b/transport_test.py "$tmp/transport.json"
python3 -B r30b/gui_test.py "$tmp/gui.json"
for f in components transport gui; do cmp "r30b/$f.json" "$tmp/$f.json"; done
echo "R30-B Xorg native surface lab subgate PASS; Wayland qualification open"
