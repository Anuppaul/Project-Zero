#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
sha256sum -c r29e/SOURCE-SHA256SUMS
(cd r29e && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r29e-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r29e/layout.py "$tmp/dbes-transition-snapshot"
cmp r29e/dbes-transition-snapshot "$tmp/dbes-transition-snapshot"
cmp r29e/dbes-transition-snapshot.hex "$tmp/dbes-transition-snapshot.hex"
python3 -B - <<'PYVERIFY'
from pathlib import Path
import struct
a=Path("r29d/dbes-transition-keyring").read_bytes()
b=Path("r29e/dbes-transition-snapshot").read_bytes()
assert len(a)==len(b)==69808
assert all(a[i]==b[i] for i in range(len(a)) if not (
    208<=i<224 or 0x121f<=i<0x1224 or 0x1c42<=i<0x1c4e or 0x10b8d<=i<0x10d3c))
ph=[struct.unpack_from("<IIQQQQQQ", b,64+56*i) for i in range(7)]
assert ph[2]==(1,5,0,0x400000,0x400000,0x10d3c,0x10d3c,4096)
assert not any(t==1 and flags&3==3 for t,flags,*_ in ph)
assert ph[-1][0:2]==(0x6474e551,6)
print("Exact patch boundaries, original file size, W^X and NX stack verified")
PYVERIFY
python3 -B r29e/test.py "$tmp/live.json"
cmp r29e/observation.json "$tmp/live.json"
echo "R29-E exact derived binary, native snapshot and replay PASS"
