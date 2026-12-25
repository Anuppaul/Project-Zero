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
python3 build_baseline.py "$tmp/c"
python3 test.py "$tmp/cases.csv"
python3 mutations.py "$tmp/mutations.csv" 2324
python3 parity.py "$tmp/parity.csv" "$tmp/c"
for f in cases mutations parity; do cmp "run/$f.csv" "$tmp/$f.csv"; done
# Previous milestone suites have published recursive verification. Recheck unchanged pins
# and their recorded evidence rather than rerunning unrelated older suites on every iteration.
for d in r23kw r23kv r23ku; do (cd "../$d" && sha256sum -c SHA256SUMS); done
