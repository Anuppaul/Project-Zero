#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 decoder_layout.py "$tmp/pz-decode"
cmp pz-decode "$tmp/pz-decode"
python3 - <<'PY'
from pathlib import Path
assert Path('pz-decode').read_bytes()==bytes.fromhex(Path('pz-decode.hex').read_text())
PY
python3 app_layout.py "$tmp"
for v in 1 2; do
 cmp "app/logcount-v$v.json" "$tmp/logcount-v$v.json"
 python3 transport.py "$tmp/logcount-v$v.json" > "$tmp/logcount-v$v.pzb"
 cmp "app/logcount-v$v.pzb" "$tmp/logcount-v$v.pzb"
 "$tmp/pz-decode" "$tmp/logcount-v$v" < "$tmp/logcount-v$v.pzb"
 cmp "app/logcount-v$v" "$tmp/logcount-v$v"
done
python3 maintenance.py "$tmp/maintenance.json"
cmp app/maintenance.json "$tmp/maintenance.json"
python3 build_baseline.py "$tmp/c"
python3 test.py "$tmp/cases.csv" "$tmp/c"
cmp run/cases.csv "$tmp/cases.csv"
