#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/sync-stage-native"
cmp sync-stage-native "$tmp/sync-stage-native"
python3 - <<'PY'
from pathlib import Path
assert Path('sync-stage-native').read_bytes()==bytes.fromhex(Path('sync-stage-native.hex').read_text())
PY
python3 build_baseline.py "$tmp/c"
python3 test.py "$tmp/cases.csv"
python3 fault.py "$tmp/fault.csv"
python3 integration.py "$tmp/integration.csv"
python3 mutations.py "$tmp/mutations.csv" 2322
python3 parity.py "$tmp/parity.csv" "$tmp/c"
for f in cases fault integration mutations parity; do cmp "run/$f.csv" "$tmp/$f.csv"; done
cd ../r23ku
./verify.sh
