#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/admit-index-native"
cmp admit-index-native "$tmp/admit-index-native"
python3 - <<'PY'
from pathlib import Path
assert Path('admit-index-native').read_bytes()==bytes.fromhex(Path('admit-index-native.hex').read_text())
PY
python3 test.py "$tmp/cases.csv" 2307
python3 transport.py "$tmp/transport.csv"
python3 ../r23kf/test.py "$tmp/kf.csv" 2306
python3 ../r23ke/test.py "$tmp/ke.csv"
python3 ../r23kf/admission.py
