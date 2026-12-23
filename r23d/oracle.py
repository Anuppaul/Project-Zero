"""Independent public lab signer and record verifier (external Python tooling)."""
from pathlib import Path
import hashlib,struct,sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from cryptography.exceptions import InvalidSignature
R=Path(__file__).resolve().parents[1]
PATHS=['r23a/profile.json','r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz','r23b/verify-profile','r23c/launch-static']
SIZES=(10116,41012,4877,3065)
DIGESTS=tuple(bytes.fromhex(s) for s in (
'313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f',
'd63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f',
'467aa8a2784e2f769ce98f0af1f31524740b2cd83e75a44240a1d18fe923535d',
'a64cd8b59d5227157433d0abc47a5c5fe5a9a8237779fbc1183f409acb2c719a'))
KEY=bytes.fromhex('e907e7a769483ff99ee47e9e7b23e557050248fdc3e998ef8b45003190ff94a9')
def signer(seed=b'Project Zero R23-D PUBLIC LAB TEST ONLY'):
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(seed).digest())
def public(k):return k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
def packet():
    parts=[(R/p).read_bytes() for p in PATHS]
    key=signer()
    assert public(key)==KEY
    header=struct.pack('<8sII32s',b'PZSDK001',1,65536,KEY)
    for p in parts:header+=struct.pack('<I32s',len(p),hashlib.sha256(p).digest())
    return header+key.sign(header)+b''.join(parts)
def check(p):
    if len(p)!=59326:return False
    if struct.unpack_from('<8sII32s',p)!=(b'PZSDK001',1,65536,KEY):return False
    pos=256
    for i,(n,d) in enumerate(zip(SIZES,DIGESTS)):
        if struct.unpack_from('<I32s',p,48+36*i)!=(n,d):return False
        if hashlib.sha256(p[pos:pos+n]).digest()!=d:return False
        pos+=n
    try:Ed25519PublicKey.from_public_bytes(KEY).verify(p[192:256],p[:192])
    except InvalidSignature:return False
    return True
if __name__=='__main__':
    if sys.argv[1:]==['sign']:
        p=packet()
        assert check(p)
        sys.stdout.buffer.write(p[:256])
    else:sys.exit(0 if check(sys.stdin.buffer.read(59327)) else 1)
