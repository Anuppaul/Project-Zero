#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/kit-install-native"
cmp kit-install-native "$tmp/kit-install-native"
python3 - <<'PY'
from pathlib import Path
assert Path('kit-install-native').read_bytes()==bytes.fromhex(Path('kit-install-native.hex').read_text())
PY
python3 build_baseline.py "$tmp/c"
python3 test.py "$tmp/cases.csv" "$tmp/c"
cmp run/cases.csv "$tmp/cases.csv"
python3 authority.py
cd ../r23kp
./verify.sh
