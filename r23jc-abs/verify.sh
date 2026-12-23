#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/launch-active"
python3 layout.py "$tmp/launch-probe" --probe
python3 layout.py "$tmp/lifecycle-probe" --lifecycle-probe
python3 layout.py "$tmp/wait-probe" --wait-probe
for name in launch-active launch-probe lifecycle-probe wait-probe; do
  cmp "$name" "$tmp/$name"
  python3 -c 'import pathlib,sys; p=pathlib.Path(sys.argv[1]); assert bytes.fromhex(p.with_name(p.name+".hex").read_text())==p.read_bytes()' "$name"
done
cmp test.py ../r23jb/test.py
cmp lifecycle.py ../r23jb/lifecycle.py
cmp generation.py ../r23jb/generation.py
python3 test.py
python3 lifecycle.py "run/lifecycle-$1.csv"
python3 compat.py
mv run/compat-final.csv "run/compat-$1.csv"
python3 generation.py
mv run/generation.csv "run/generation-$1.csv"
python3 deadline.py "run/deadline-$1.csv"
