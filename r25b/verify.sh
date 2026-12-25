#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 link_layout.py "$tmp/pz-link2"
cmp pz-link2 "$tmp/pz-link2"
python3 - <<'PY'
from pathlib import Path
assert Path('pz-link2').read_bytes()==bytes.fromhex(Path('pz-link2.hex').read_text())
PY
for p in fixtures/*.pzl; do
 "$tmp/pz-link2" < "$p" > "$tmp/linked"
 cmp "${p%.pzl}.elf" "$tmp/linked"
done
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
