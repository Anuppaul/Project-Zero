#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/install-native"
cmp install-native "$tmp/install-native"
python3 - <<'PY'
from pathlib import Path
assert Path('install-native').read_bytes()==bytes.fromhex(Path('install-native.hex').read_text())
PY
python3 test.py
python3 mutations.py "$tmp/mutations.csv" 2310
cmp run/mutations.csv "$tmp/mutations.csv"
python3 ../r23ki/test.py "$tmp/ki.csv"
python3 ../r23ki/fault.py "$tmp/ki-fault.csv"
python3 ../r23ki/integration.py "$tmp/ki-integration.csv"
