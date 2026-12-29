#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
[ "$(findmnt -fn -o FSTYPE -T "$PWD")" = ext4 ]
[ "$(findmnt -fn -o FSTYPE -T /dev/shm)" = tmpfs ]
sha256sum -c r29l/SOURCE-SHA256SUMS
(cd r29l && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d "$PWD/.r29l-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
for i in 1 2; do
  python3 -B r29l/recovery_layout.py "$i" "$tmp/dbes-recovery-rc$i"
  cmp "r29l/dbes-recovery-rc$i" "$tmp/dbes-recovery-rc$i"
done
python3 -B r29l/layout.py "$tmp/dbes-release"
cmp r29l/dbes-release "$tmp/dbes-release"
cmp r29l/dbes-release.dispatcher.hex "$tmp/dbes-release.dispatcher.hex"
python3 -B - <<'PY'
from pathlib import Path
import struct
b=Path("r29l/dbes-release").read_bytes()
parts=[Path(p).read_bytes() for p in ("r29j/dbes-transition-bootstrap","r28b/dbes-deploy","r28e/dbes-deploy-rc2","r28a/dist/project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64.tar.gz","r28e/dist/project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64.tar.gz","r29l/dbes-recovery-rc1","r29l/dbes-recovery-rc2")]
assert len(b)==540240 and b[2211:]==b"".join(parts)
assert bytes.fromhex(Path("r29l/dbes-release.dispatcher.hex").read_text())==b[:2211]
for image,n in ((b,540240),(parts[-2],37320),(parts[-1],38147)):
    assert len(image)==n and struct.unpack_from("<HHI",image,16)==(2,62,1)
    assert struct.unpack_from("<H",image,56)==(2,)
    ph=[struct.unpack_from("<IIQQQQQQ",image,64+56*i) for i in range(2)]
    assert ph[0]==(1,5,0,0x400000,0x400000,n,n,4096)
    assert ph[1][:2]==(0x6474e551,6)
print("Static RX ELFs, NX stacks, exact dispatcher and seven embedded components verified")
PY
python3 -B r29l/test.py "$tmp/live.json"
cmp r29l/observation.json "$tmp/live.json"
echo "R29-L unified release-tree recovery PASS"
