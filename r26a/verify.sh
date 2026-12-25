#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd ../r25g && sha256sum -c SHA256SUMS) > "$tmp/r25g-replay.txt"
cmp run/r25g-hash-replay.txt "$tmp/r25g-replay.txt"
python3 sdk_layout.py "$tmp/pz-sdk"
cmp pz-sdk "$tmp/pz-sdk"
python3 - <<'PY'
from pathlib import Path
import json
from catalog import inventory,pack,entries
assert Path('pz-sdk').read_bytes()==bytes.fromhex(Path('pz-sdk.hex').read_text())
assert inventory()==json.loads(Path('inventory.json').read_text())
assert pack(entries())==Path('fixtures/catalog.pzc').read_bytes()
PY
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
