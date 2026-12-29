#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r29h/SOURCE-SHA256SUMS
(cd r29h && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r29h-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r29h/layout.py "$tmp/dbes-transition-safe"
cmp r29h/dbes-transition-safe "$tmp/dbes-transition-safe"
cmp r29h/dbes-transition-safe.hex "$tmp/dbes-transition-safe.hex"
python3 -B - <<'PY'
from pathlib import Path
import struct
a=Path("r29g/dbes-transition-rekey").read_bytes()
b=Path("r29h/dbes-transition-safe").read_bytes()
assert len(a)==len(b)==69808
assert all(a[i]==b[i] for i in range(len(a)) if not (
    0x400<=i<0x584 or 0x312<=i<0x318 or 0x332<=i<0x33e or 0x3579<=i<0x3581))
assert not any(a[0x400:0x1000])
ph=[struct.unpack_from("<IIQQQQQQ",b,64+56*i) for i in range(7)]
assert ph[2]==(1,5,0,0x400000,0x400000,0x10ffe,0x10ffe,4096)
assert not any(t==1 and flags&3==3 for t,flags,*_ in ph)
assert ph[-1][0:2]==(0x6474e551,6)
assert a[:0x300]==b[:0x300] and a[0x11000:]==b[0x11000:]
print("Patch boundaries, original dynamic tables, W^X and NX stack verified")
PY
python3 -B r29h/test.py "$tmp/live.json"
cmp r29h/observation.json "$tmp/live.json"
echo "R29-H exact native safe keyring update and inherited replay PASS"
