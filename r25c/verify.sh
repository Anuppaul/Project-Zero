#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 inspect_layout.py "$tmp/pz-inspect"
cmp pz-inspect "$tmp/pz-inspect"
python3 - <<'PY'
from pathlib import Path
assert Path('pz-inspect').read_bytes()==bytes.fromhex(Path('pz-inspect.hex').read_text())
PY
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
