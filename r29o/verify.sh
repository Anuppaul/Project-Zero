#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
[ "$(findmnt -fn -o FSTYPE -T "$PWD")" = ext4 ]
[ "$(findmnt -fn -o FSTYPE -T /dev/shm)" = tmpfs ]
sha256sum -c r29o/SOURCE-SHA256SUMS
(cd r29o && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r29o-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r29o/policy.py "$tmp/initial.policy"
cmp r29o/initial.policy "$tmp/initial.policy"
python3 -B r29o/checker_layout.py "$tmp/dbes-dist-checker"
cmp r29o/dbes-dist-checker "$tmp/dbes-dist-checker"
python3 -B r29o/layout.py "$tmp/dbes-dist-trust"
cmp r29o/dbes-dist-trust "$tmp/dbes-dist-trust"
cmp r29o/dbes-dist-trust.hex "$tmp/dbes-dist-trust.hex"
python3 -B - <<'PY'
from pathlib import Path
import struct
a=Path("r29o/dbes-dist-trust").read_bytes()
c=Path("r29o/dbes-dist-checker").read_bytes()
assert len(a)==18526 and len(c)==16560 and a[-len(c):]==c
assert bytes.fromhex(Path("r29o/dbes-dist-trust.hex").read_text())==a
for b,phnum in ((a,2),(c,7)):
    assert struct.unpack_from("<HHI",b,16)==(2,62,1) and struct.unpack_from("<H",b,56)==(phnum,)
    ph=[struct.unpack_from("<IIQQQQQQ",b,64+56*i) for i in range(phnum)]
    assert not any(x[0]==1 and x[1]&3==3 for x in ph)
    assert ph[-1][:2]==(0x6474e551,6)
    assert (any(x[0]==3 for x in ph))==(phnum==7)
print("Exact embedded checker, non-WX loads, NX stacks")
PY
python3 -B r29o/test.py "$tmp/live.json"
cmp r29o/observation.json "$tmp/live.json"
echo "R29-O native distribution trust journal and authenticated lifecycle PASS"
