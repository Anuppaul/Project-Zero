#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
[ "$(findmnt -fn -o FSTYPE -T "$PWD")" = ext4 ]
[ "$(findmnt -fn -o FSTYPE -T /dev/shm)" = tmpfs ]
sha256sum -c r29j/SOURCE-SHA256SUMS
(cd r29j && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r29j-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r29j/layout.py "$tmp/dbes-transition-bootstrap"
cmp r29j/dbes-transition-bootstrap "$tmp/dbes-transition-bootstrap"
cmp r29j/dbes-transition-bootstrap.hex "$tmp/dbes-transition-bootstrap.hex"
python3 -B - <<'PY'
from pathlib import Path
import struct
b=Path("r29j/dbes-transition-bootstrap").read_bytes()
p=Path("r29h/dbes-transition-safe").read_bytes()
assert len(b)==74589 and len(p)==69808 and b[-len(p):]==p
assert struct.unpack_from("<HHI",b,16)==(2,62,1)
assert struct.unpack_from("<H",b,56)==(2,)
ph=[struct.unpack_from("<IIQQQQQQ",b,64+56*i) for i in range(2)]
assert ph[0]==(1,5,0,0x400000,0x400000,len(b),len(b),4096)
assert ph[1][:2]==(0x6474e551,6)
print("Exact embedded bytes, static RX ELF and NX stack verified")
PY
python3 -B r29j/test.py "$tmp/live.json"
cmp r29j/observation.json "$tmp/live.json"
echo "R29-J exact native bootstrap, stage recovery and inherited replay PASS"
