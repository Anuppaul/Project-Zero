#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/gunzip-native"
cmp gunzip-native "$tmp/gunzip-native"
python3 - <<'PY2'
from pathlib import Path
p=Path('gunzip-native');assert p.read_bytes()==bytes.fromhex(Path('gunzip-native.hex').read_text())
PY2
python3 test.py "$tmp/cases.csv"
python3 edge.py "$tmp/edge.csv"
python3 admission.py
