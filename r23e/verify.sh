#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp"
for f in admit-release admit-probe consume-release; do
  cmp "$f" "$tmp/$f"
  cmp "$f.hex" "$tmp/$f.hex"
done
python3 -c 'from pathlib import Path; assert all(bytes.fromhex(Path(n+".hex").read_text())==Path(n).read_bytes() for n in ("admit-release","admit-probe","consume-release"))'
python3 test.py
