#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/launch-active"
python3 layout.py "$tmp/launch-probe" --probe
python3 layout.py "$tmp/lifecycle-probe" --lifecycle-probe
for name in launch-active launch-probe lifecycle-probe; do
  cmp "$name" "$tmp/$name"
  python3 -c 'import pathlib,sys; p=pathlib.Path(sys.argv[1]); assert bytes.fromhex(p.with_name(p.name+".hex").read_text())==p.read_bytes()' "$name"
done
cmp lifecycle.py ../r23ja/lifecycle.py
python3 test.py
python3 lifecycle.py "$1"
python3 compat.py
python3 generation.py
