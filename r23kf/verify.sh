#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/ustar-native"
cmp ustar-native "$tmp/ustar-native"
python3 - <<'PY'
from pathlib import Path
assert Path('ustar-native').read_bytes()==bytes.fromhex(Path('ustar-native.hex').read_text())
PY
python3 test.py "$tmp/cases.csv" 2306
python3 admission.py
python3 ../r23ke/test.py "$tmp/ke.csv"
# Full exhaustive coverage (writes stream summary under run): python3 edge.py "$tmp/edge.csv.gz"
