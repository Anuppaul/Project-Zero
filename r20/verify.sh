#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r20/SHA256SUMS
for app in crc stats abi; do
    bash r20/build.sh "$app" | cmp - "r20/$app"
done
python3 r20/test.py
python3 r20/summarize.py r20/run/samples.csv | diff -u r20/run/summary.csv -
python3 - <<'PY'
from pathlib import Path
import re
raw=''.join(Path('r20/lib/stream.z').read_text().split())
tokens=re.findall(r'[:%]\.[A-Za-z]{2}|[0-9A-F]{2}',raw)
assert ''.join(tokens)==raw
n=sum(0 if t.startswith(':') else 4 if t.startswith('%') else 1 for t in tokens)
a=Path('r20/crc').read_bytes()
b=Path('r20/stats').read_bytes()
assert a[0x1050:0x1050+n]==b[0x1050:0x1050+n]
print('Shared stream block byte identity PASS',n,'bytes')
PY
