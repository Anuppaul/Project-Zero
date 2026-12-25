#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 patch_layout.py "$tmp/pz-patch"
cmp pz-patch "$tmp/pz-patch"
python3 - <<'PY'
from pathlib import Path
assert Path('pz-patch').read_bytes()==bytes.fromhex(Path('pz-patch.hex').read_text())
PY
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
