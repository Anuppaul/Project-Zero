#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd ../r26a && sha256sum -c SHA256SUMS) > "$tmp/r26a-replay.txt"
cmp run/r26a-hash-replay.txt "$tmp/r26a-replay.txt"
python3 - <<'PY'
from pathlib import Path
import json
from services import metadata
from fixtures import evidence
assert metadata()==json.loads(Path('services.json').read_text())
for name, data in evidence().items():
 assert Path('fixtures', name).read_bytes()==data, name
PY
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
