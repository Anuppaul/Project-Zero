#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r24e-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
(cd r24e && sha256sum -c SHA256SUMS)
python3 r26g/verify_archive.py r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz --archive-sha 0b8394461586c39d83f431b81268009c33bacd1f274c1e0f10ce3226968c021b --manifest-sha 181ce42d09a6874de9d49f8c0ea7725ffa568b10660a78b4063b7b4beab52035 --out "$tmp/kit"
python3 r24e/layout.py --kit "$tmp/kit" --out "$tmp/fixtures"
for f in csv-profile-v1 csv-profile-v2 csv-profile-v1.pzs csv-profile-v2.pzs forward.pzp reverse.pzp; do cmp "$tmp/fixtures/$f" "r24e/fixtures/$f"; done
python3 - <<'PY'
from pathlib import Path
p=Path('r24e/fixtures')
for n in ('csv-profile-v1','csv-profile-v2'):
 assert bytes.fromhex((p/(n+'.hex')).read_text())==(p/n).read_bytes()
PY
python3 r24e/test.py --kit "$tmp/kit" --fixtures "$tmp/fixtures" --report "$tmp/cases.csv"
cmp r24e/cases.csv "$tmp/cases.csv"
printf '%s\n' 'R24-E exact native build, maintenance, isolation and case matrix verified.'
