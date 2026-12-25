#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/deploy-native"
cmp deploy-native "$tmp/deploy-native"
python3 - <<'PY'
from pathlib import Path
assert Path('deploy-native').read_bytes()==bytes.fromhex(Path('deploy-native.hex').read_text())
PY
python3 pack.py build "$tmp/dist"
for f in dist/*; do cmp "$f" "$tmp/dist/${f##*/}"; done
python3 pack.py verify dist
python3 build_baseline.py "$tmp/c"
python3 test.py "$tmp/cases.csv" "$tmp/c"
cmp run/cases.csv "$tmp/cases.csv"
python3 authority.py
cd ../r23kr
./verify.sh
