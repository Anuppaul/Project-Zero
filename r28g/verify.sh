#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28g-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28g/SOURCE-SHA256SUMS
(cd r28g && sha256sum -c SHA256SUMS)
python3 r28g/deploy_layout.py "$tmp/deploy"
python3 r28g/recovery_layout.py "$tmp/recovery"
cmp r28g/dbes-deploy "$tmp/deploy"
cmp r28g/dbes-recovery "$tmp/recovery"
python3 - <<'PY'
from pathlib import Path
import struct
for p in (Path('r28g/dbes-deploy'),Path('r28g/dbes-recovery')):
 b=p.read_bytes()
 assert bytes.fromhex(p.with_suffix('.hex').read_text())==b
 assert b[:7]==b'\x7fELF\x02\x01\x01'
 assert struct.unpack_from('<HH',b,16)==(2,62)
 assert struct.unpack_from('<HH',b,54)==(56,2)
 assert struct.unpack_from('<IIQQQQQQ',b,64)==(1,5,0,0x400000,0x400000,len(b),len(b),4096)
 assert struct.unpack_from('<IIQQQQQQ',b,120)==(0x6474e551,6,0,0,0,0,0,16)
print('Both static ELF/hex artifacts exact; RX load and non-executable stack.')
PY
python3 r28g/test.py "$tmp/cases.csv"
cmp r28g/cases.csv "$tmp/cases.csv"
python3 r28g/test_extra.py "$tmp/extra-cases.csv"
cmp r28g/extra-cases.csv "$tmp/extra-cases.csv"
echo 'R28-G deterministic native lifecycle replay passed; unsigned lab only.'
