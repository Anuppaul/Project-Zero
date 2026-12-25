#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 repr_layout.py "$tmp/pz-repr"
cmp pz-repr "$tmp/pz-repr"
python3 - <<'PY'
from dictionary import FORMS
from pathlib import Path
import json
assert Path('pz-repr').read_bytes()==bytes.fromhex(Path('pz-repr.hex').read_text())
x=json.loads(Path('dictionary.json').read_text())
assert x['forms']==[dict(id=i,prefix_hex=p.hex(),middle_bytes=m,suffix_hex=s.hex(),expanded_size=len(p)+m+len(s)) for i,(p,m,s) in enumerate(FORMS,16)]
PY
python3 test.py "$tmp/cases.csv" "$tmp/sizes.csv"
cmp run/cases.csv "$tmp/cases.csv"
cmp run/sizes.csv "$tmp/sizes.csv"
