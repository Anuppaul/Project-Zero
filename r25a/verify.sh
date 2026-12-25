#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 link_layout.py "$tmp/pz-link"
cmp pz-link "$tmp/pz-link"
python3 - <<'PY'
from pathlib import Path
assert Path('pz-link').read_bytes()==bytes.fromhex(Path('pz-link.hex').read_text())
PY
for n in hello backward sha256; do
 "$tmp/pz-link" < "fixtures/$n.pzl" > "$tmp/$n.elf"
 cmp "fixtures/$n.elf" "$tmp/$n.elf"
done
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
