#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/stage-native"
cmp stage-native "$tmp/stage-native"
python3 - <<'PY'
from pathlib import Path
assert Path('stage-native').read_bytes()==bytes.fromhex(Path('stage-native.hex').read_text())
PY
python3 test.py "$tmp/cases.csv" 2308
python3 fault.py "$tmp/fault.csv"
python3 integration.py "$tmp/integration.csv"
python3 ../r23kg/test.py "$tmp/kg.csv" 2307
