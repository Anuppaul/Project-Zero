#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
[ "$(findmnt -fn -o FSTYPE -T "$PWD")" = ext4 ]
[ "$(findmnt -fn -o FSTYPE -T /dev/shm)" = tmpfs ]
sha256sum -c r29m/SOURCE-SHA256SUMS
(cd r29m && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r29m-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r29m/make_fixture.py "$tmp/release.manifest"
cmp r29m/release.manifest "$tmp/release.manifest"
python3 -B r29m/checker_layout.py "$tmp/dbes-auth-checker"
cmp r29m/dbes-auth-checker "$tmp/dbes-auth-checker"
python3 -B r29m/layout.py "$tmp/dbes-release-auth"
cmp r29m/dbes-release-auth "$tmp/dbes-release-auth"
cmp r29m/dbes-release-auth.hex "$tmp/dbes-release-auth.hex"
python3 -B - <<'PY'
from pathlib import Path
import struct
a=Path("r29m/dbes-release-auth").read_bytes()
c=Path("r29m/dbes-auth-checker").read_bytes()
m=Path("r29m/release.manifest").read_bytes()
assert len(a)==9120 and len(c)==8368 and len(m)==608 and a[-len(c):]==c
assert bytes.fromhex(Path("r29m/dbes-release-auth.hex").read_text())==a
for b,phnum in ((a,2),(c,7)):
    assert struct.unpack_from("<HHI",b,16)==(2,62,1) and struct.unpack_from("<H",b,56)==(phnum,)
    ph=[struct.unpack_from("<IIQQQQQQ",b,64+56*i) for i in range(phnum)]
    assert not any(x[0]==1 and x[1]&3==3 for x in ph)
    assert ph[-1][:2]==(0x6474e551,6)
    assert (any(x[0]==3 for x in ph))==(phnum==7)
assert b"libsodium.so.23\0sodium_init\0crypto_sign_verify_detached\0" in c
print("Exact embedded checker, fixed manifest, non-WX load segments and NX stacks verified")
PY
python3 -B r29m/test.py "$tmp/live.json"
cmp r29m/observation.json "$tmp/live.json"
echo "R29-M native offline release authentication PASS"
