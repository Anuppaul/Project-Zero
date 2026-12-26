#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28f-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
(cd r28f && sha256sum -c SHA256SUMS)
(cd r28f/dist && sha256sum -c SHA256SUMS)
python3 r28f/pack.py --out "$tmp/dist"
for n in MANIFEST.json SHA256SUMS release.json project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64.tar.gz; do cmp "r28f/dist/$n" "$tmp/dist/$n"; done
python3 r28f/layout.py "$tmp/verifier"
cmp r28f/dbes-verify-tree "$tmp/verifier"
python3 - <<'PY'
from pathlib import Path
p=Path('r28f/dbes-verify-tree')
assert bytes.fromhex(p.with_suffix('.hex').read_text())==p.read_bytes()
PY
python3 r28f/test.py --dist "$tmp/dist" --verifier "$tmp/verifier" --report "$tmp/cases.csv"
cmp r28f/cases.csv "$tmp/cases.csv"
printf '%s\n' 'R28-F exact archive, native verifier, runtime and case matrix reproduced; unsigned lab only.'
