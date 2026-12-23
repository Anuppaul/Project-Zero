#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22f1/SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22f1/layout.py "$tmp"
python3 r22f1/batch_layout.py "$tmp"
for f in server server.hex diag-frozen diag-frozen.hex diag-reuse diag-reuse.hex pair-server pair-server.hex pair-server.map private-engine.bin private-engine.hex private-engine.map; do cmp "r22f1/$f" "$tmp/$f"; done
python3 r22f1/pair_probe.py
python3 r22f1/test.py reuse
python3 r22f1/test.py pair
python3 r22f1/bench.py summary r22f1/run > "$tmp/summary"
cmp "$tmp/summary" r22f1/run/summary.csv
python3 r22f1/pair_bench.py summary r22f1/run > "$tmp/pair-summary"
cmp "$tmp/pair-summary" r22f1/run/pair-summary.csv
python3 r22f1/memory.py summary r22f1/run > "$tmp/memory-summary"
cmp "$tmp/memory-summary" r22f1/run/memory-summary.csv
python3 - <<'PY'
import sys,pathlib,csv,statistics
sys.path.insert(0,'r22f1')
from hash_probe import build,VARIANTS
r=pathlib.Path('r22f1/run')
for v in VARIANTS:assert build(v)==(r/f'hash-{v}.bin').read_bytes()
rows=list(csv.DictReader(open(r/'hash-profile.csv')))
keys={(int(x['repeat']),int(x['group']),x['variant']) for x in rows}
assert len(rows)==len(keys) and keys=={(i,g,v) for i in (1,2) for g in range(15) for v in VARIANTS}
s=''.join(f'{i} {v} {statistics.median(int(x["cpu_ns"])/int(x["bytes"]) for x in rows if int(x["repeat"])==i and x["variant"]==v)}\n' for i in (1,2) for v in VARIANTS)
assert s==(r/'hash-profile.txt').read_text()
PY
