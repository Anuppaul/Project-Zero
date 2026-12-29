#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
[ "$(findmnt -fn -o FSTYPE -T "$PWD")" = ext4 ]
[ "$(findmnt -fn -o FSTYPE -T /dev/shm)" = tmpfs ]
sha256sum -c r29n/SOURCE-SHA256SUMS
(cd r29n && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r29n-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r29n/checker_layout.py "$tmp/dbes-auth-run-checker"
cmp r29n/dbes-auth-run-checker "$tmp/dbes-auth-run-checker"
python3 -B r29n/layout.py "$tmp/dbes-auth-run"
cmp r29n/dbes-auth-run "$tmp/dbes-auth-run"
cmp r29n/dbes-auth-run.hex "$tmp/dbes-auth-run.hex"
python3 -B - <<'PY'
from pathlib import Path
import struct
a=Path("r29n/dbes-auth-run").read_bytes()
c=Path("r29n/dbes-auth-run-checker").read_bytes()
assert len(a)==14013 and len(c)==12464 and a[-len(c):]==c
assert bytes.fromhex(Path("r29n/dbes-auth-run.hex").read_text())==a
for b,phnum in ((a,2),(c,7)):
    assert struct.unpack_from("<HHI",b,16)==(2,62,1) and struct.unpack_from("<H",b,56)==(phnum,)
    ph=[struct.unpack_from("<IIQQQQQQ",b,64+56*i) for i in range(phnum)]
    assert not any(x[0]==1 and x[1]&3==3 for x in ph)
    assert ph[-1][:2]==(0x6474e551,6)
    assert (any(x[0]==3 for x in ph))==(phnum==7)
assert b"libsodium.so.23\0sodium_init\0crypto_sign_verify_detached\0" in c
print("Exact embedded checker, non-WX segments, NX stacks verified")
PY
python3 -B r29n/test.py "$tmp/live.json"
cmp r29n/observation.json "$tmp/live.json"
echo "R29-N authenticated sealed execution and native lifecycle PASS"
