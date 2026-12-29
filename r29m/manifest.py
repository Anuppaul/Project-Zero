"""Offline manifest packing, exact profile pins; no runtime dependency."""
import hashlib,struct,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
RELEASE=ROOT/"r29l/dbes-release"
PIN="9777a5f647da09483ab425248a9f157d9287b1ab61297eef6196df6ba83aed50"
N=540240
PUB=bytes.fromhex("ae176371ec2ab82850a13f0c7338974f898bc84f728aca7cb12df3d7000ae7ab")
KEY_ID=bytes.fromhex("5ec2a70da63e96526606ea0bbe6bd28d")
HEADER=96;RECORD=56;COUNT=8;BODY=HEADER+RECORD*COUNT;MANIFEST=BODY+64
PARTS=(
 ("r29l/dbes-release.dispatcher.hex",2211,1),
 ("r29j/dbes-transition-bootstrap",74589,1),
 ("r28b/dbes-deploy",76724,1),
 ("r28e/dbes-deploy-rc2",78400,1),
 ("r28a/dist/project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64.tar.gz",119996,2),
 ("r28e/dist/project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64.tar.gz",112853,2),
 ("r29l/dbes-recovery-rc1",37320,1),
 ("r29l/dbes-recovery-rc2",38147,1),
)
def sha(b):return hashlib.sha256(b).digest()
def profile():
    assert sha(PUB)[:16]==KEY_ID
    artifact=RELEASE.read_bytes();assert len(artifact)==N and sha(artifact).hex()==PIN
    head=struct.pack("<8sIIQQIIII32s16s",b"PZREL001",1,HEADER,N,1,COUNT,1,1,0,sha(artifact),KEY_ID)
    result=[];off=0
    for i,(path,n,kind) in enumerate(PARTS,1):
        p=ROOT/path
        b=bytes.fromhex(p.read_text()) if i==1 else p.read_bytes()
        assert len(b)==n and artifact[off:off+n]==b
        result.append((i,kind,off,n,sha(b)))
        off+=n
    assert off==N and len(head)==HEADER
    body=head+b"".join(struct.pack("<IIQQ32s",*r) for r in result)
    assert len(body)==BODY
    return body,result
def sha_native():
    p=ROOT/PARTS[4][0]
    assert sha(p.read_bytes()).hex()=="b177b1d65740dc0484c9ea20365aef4bc59a250efc82c23636d6779f176e414f"
    with tarfile.open(p) as t:
        name="project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64/r26a/fixtures/catalog.pzc"
        b=t.extractfile(name).read()
    count=struct.unpack_from("<I",b,12)[0]
    body=b[24+56*count:24+56*count+965]
    assert len(body)==965 and sha(body).hex()=="e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000"
    return body
