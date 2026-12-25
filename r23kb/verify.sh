#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/status-recover"
cmp status-recover "$tmp/status-recover"
for phase in before-unlink after-unlink after-sync; do
 python3 layout.py "$tmp/probe-$phase" "$phase"
 cmp "probe-$phase" "$tmp/probe-$phase"
done
python3 - <<'PY2'
from pathlib import Path
for n in ('status-recover','probe-before-unlink','probe-after-unlink','probe-after-sync'):
 p=Path(n);assert p.read_bytes()==bytes.fromhex(Path(n+'.hex').read_text())
PY2
python3 test.py
python3 integration.py "$tmp/integration.csv"
python3 compatibility.py
