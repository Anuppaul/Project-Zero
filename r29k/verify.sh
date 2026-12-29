#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
[ "$(findmnt -fn -o FSTYPE -T "$PWD")" = ext4 ]
[ "$(findmnt -fn -o FSTYPE -T /dev/shm)" = tmpfs ]
sha256sum -c r29k/SOURCE-SHA256SUMS
(cd r29k && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r29k-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r29k/layout.py "$tmp/dbes-release"
cmp r29k/dbes-release "$tmp/dbes-release"
cmp r29k/dbes-release.dispatcher.hex "$tmp/dbes-release.dispatcher.hex"
python3 -B - <<'PY'
from pathlib import Path
import struct
b=Path("r29k/dbes-release").read_bytes()
parts=[Path(p).read_bytes() for p in ("r29j/dbes-transition-bootstrap","r28b/dbes-deploy","r28e/dbes-deploy-rc2","r28a/dist/project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64.tar.gz","r28e/dist/project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64.tar.gz")]
assert len(b)==464385 and b[1823:]==b"".join(parts)
assert bytes.fromhex(Path("r29k/dbes-release.dispatcher.hex").read_text())==b[:1823]
assert struct.unpack_from("<HHI",b,16)==(2,62,1)
assert struct.unpack_from("<H",b,56)==(2,)
ph=[struct.unpack_from("<IIQQQQQQ",b,64+56*i) for i in range(2)]
assert ph[0]==(1,5,0,0x400000,0x400000,len(b),len(b),4096)
assert ph[1][:2]==(0x6474e551,6)
print("Static RX ELF, NX stack, exact dispatcher and five embedded components verified")
PY
python3 -B r29k/test.py "$tmp/live.json"
cmp r29k/observation.json "$tmp/live.json"
echo "R29-K unified native deployment and signed lifecycle PASS"
