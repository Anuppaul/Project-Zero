#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/verify-profile-fd"
cmp verify-profile-fd "$tmp/verify-profile-fd"
python3 - <<'PY'
from pathlib import Path
assert Path('verify-profile-fd').read_bytes()==bytes.fromhex(Path('verify-profile-fd.hex').read_text())
PY
python3 build_baseline.py "$tmp/c"
python3 test.py "$tmp/cases.csv" "$tmp/c"
cmp run/cases.csv "$tmp/cases.csv"
python3 authority.py
cd ../r23ks
./verify.sh
