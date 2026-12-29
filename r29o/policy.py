"""External packing and publicly reproducible lab fixtures, never production keys."""
import hashlib,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r29m"))
from manifest import profile,PUB
ROOT_PUB=bytes.fromhex("ce6dc4a00c107e5fbe0bb70b6a9ff849ab5bfd133aeec125df1e4f0ac02c75f7")
P_HEAD=80;P_SLOT=56;P_BODY=248;P_N=312;SLOTS=3;EPOCHS=8
def sha(b):return hashlib.sha256(b).digest()
def signer(name):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    seed=b"Project Zero R29-M PUBLIC LAB DISTRIBUTION ROOT ONLY" if name=="A" else ("Project Zero R29-O PUBLIC LAB "+("POLICY ROOT" if name=="root" else "DELEGATE "+name)+" ONLY").encode()
    return Ed25519PrivateKey.from_private_bytes(sha(seed))
def public(name):
    from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
    return signer(name).public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
def make(epoch,floor,ceiling,previous,slots):
    assert len(slots)<=SLOTS
    head=struct.pack("<8sIIQQQ32sQ",b"PZTRUST1",1,P_BODY,epoch,floor,ceiling,sha(previous) if previous else bytes(32),0)
    entries=[]
    for state,name in slots:
        p=public(name);entries.append(struct.pack("<II16s32s",state,0,sha(p)[:16],p))
    body=head+b"".join(entries)+bytes(P_SLOT*(SLOTS-len(entries)))
    assert len(body)==P_BODY and public("root")==ROOT_PUB and public("A")==PUB
    return body+signer("root").sign(body)
def manifest(generation,key):
    b=bytearray(profile()[0]);struct.pack_into("<Q",b,24,generation);b[80:96]=sha(public(key))[:16]
    return bytes(b)+signer(key).sign(bytes(b))
if __name__=="__main__":
    p=Path(sys.argv[1]);p.write_bytes(make(1,1,1,None,[(1,"A")]))
