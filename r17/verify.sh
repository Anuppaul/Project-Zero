#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r17/run/baseline.sha256
python3 r17/native.py
python3 - <<'PY'
from pathlib import Path
import subprocess
p=Path("r17/worker")
assert p.read_bytes()==bytes.fromhex(Path("r17/worker.hex").read_text())
assert p.stat().st_size==129
c=subprocess.Popen([p.resolve()])
try:
    c.wait(.15)
except subprocess.TimeoutExpired:
    c.terminate()
    assert c.wait(2)==-15
else:
    raise AssertionError("Worker did not block")
print("Worker image, idle lifetime and cleanup PASS")
PY
for rev in r13 r14 r16; do
    bash "$rev/build.sh" | cmp - "$rev/resources"
    echo "$rev byte identity PASS"
done
bash r16/test-label.sh
bash r16/test-cell.sh
bash r16/test-graph.sh
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp r17/run/samples.csv "$tmp/"
python3 r17/report.py "$tmp"
for name in paired.csv summary.csv scaling.svg; do
    cmp "$tmp/$name" "r17/run/$name"
done
echo 'Reproduced medians, paired differences and SVG PASS'
