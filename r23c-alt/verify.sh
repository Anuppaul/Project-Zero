#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
sha256sum -c r23c-alt/SHA256SUMS
python3 r23c-alt/layout.py "$tmp/launch"
python3 r23c-alt/layout.py "$tmp/launch-diag" --diagnostic
cmp r23c-alt/launch "$tmp/launch"
cmp r23c-alt/launch-diag "$tmp/launch-diag"
python3 - <<'PY'
from pathlib import Path
for name in ('launch','launch-diag'):
 p=Path('r23c-alt')/name
 assert bytes.fromhex(p.with_suffix('.hex').read_text())==p.read_bytes()
PY
python3 r23c-alt/test.py --output "${1:-$tmp/results}"
