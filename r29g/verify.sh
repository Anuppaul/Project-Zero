#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r29g/SOURCE-SHA256SUMS
(cd r29g && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r29g-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r29g/layout.py "$tmp/dbes-transition-rekey"
cmp r29g/dbes-transition-rekey "$tmp/dbes-transition-rekey"
cmp r29g/dbes-transition-rekey.hex "$tmp/dbes-transition-rekey.hex"
python3 -B - <<'PY'
from pathlib import Path
import struct
a=Path("r29f/dbes-transition-recovery").read_bytes()
b=Path("r29g/dbes-transition-rekey").read_bytes()
assert len(a)==len(b)==69808
assert all(a[i]==b[i] for i in range(len(a)) if not (
    0x300<=i<0x3ee or 0x1e86<=i<0x1e92 or
    0x10d4e<=i<0x10d54 or 0x10d6a<=i<0x10d76))
assert not any(a[0x300:0x1000])
ph=[struct.unpack_from("<IIQQQQQQ",b,64+56*i) for i in range(7)]
assert ph[2]==(1,5,0,0x400000,0x400000,0x10ffe,0x10ffe,4096)
assert not any(t==1 and flags&3==3 for t,flags,*_ in ph)
assert ph[-1][0:2]==(0x6474e551,6)
dynamic=dict(struct.unpack_from("<QQ",b,ph[4][2]+i) for i in range(0,ph[4][5],16))
assert dynamic[7]-0x400000+dynamic[8]<=0x300
assert a[:0x300]==b[:0x300] and a[0x11000:]==b[0x11000:]
print("Patch boundaries, original dynamic tables, W^X and NX stack verified")
PY
python3 -B r29g/test.py "$tmp/live.json"
cmp r29g/observation.json "$tmp/live.json"
echo "R29-G exact native rekey and inherited replay PASS"
