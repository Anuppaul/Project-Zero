#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r29f/SOURCE-SHA256SUMS
(cd r29f && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r29f-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r29f/layout.py "$tmp/dbes-transition-recovery"
cmp r29f/dbes-transition-recovery "$tmp/dbes-transition-recovery"
cmp r29f/dbes-transition-recovery.hex "$tmp/dbes-transition-recovery.hex"
python3 -B - <<'PY'
from pathlib import Path
import struct
a=Path("r29e/dbes-transition-snapshot").read_bytes()
b=Path("r29f/dbes-transition-recovery").read_bytes()
assert len(a)==len(b)==69808
assert all(a[i]==b[i] for i in range(len(a)) if not (
    208<=i<224 or 0x10b9f<=i<0x10ba5 or 0x10bc8<=i<0x10bd4 or 0x10d3c<=i<0x10ffe))
ph=[struct.unpack_from("<IIQQQQQQ",b,64+56*i) for i in range(7)]
assert ph[2]==(1,5,0,0x400000,0x400000,0x10ffe,0x10ffe,4096)
assert not any(t==1 and flags&3==3 for t,flags,*_ in ph)
assert ph[-1][0:2]==(0x6474e551,6)
print("Patch boundaries, ELF length, W^X and NX stack verified")
PY
python3 -B r29f/test.py "$tmp/live.json"
cmp r29f/observation.json "$tmp/live.json"
echo "R29-F native exact recovery, inherited replay and binary identity PASS"
