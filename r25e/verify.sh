#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 flow_layout.py "$tmp/pz-flow"
cmp pz-flow "$tmp/pz-flow"
python3 - <<'PY'
from pathlib import Path
from catalog import CAT,digest
from flow_layout import tools
import json
assert Path('pz-flow').read_bytes()==bytes.fromhex(Path('pz-flow.hex').read_text())
c=json.loads(Path('catalog.json').read_text())
for item in c['components']:
 b=CAT[item['id']];assert (len(b),digest(b).hex())==(item['size'],item['sha256'])
for item in c['embedded_tools']:
 b=tools()[item['role']];assert (len(b),digest(b).hex())==(item['size'],item['sha256'])
PY
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
