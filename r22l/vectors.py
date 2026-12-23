"""External signing oracle. Publicly reproducible TEST keys only."""
from pathlib import Path
from hashlib import sha256
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
R=Path(__file__).resolve().parent
def signer(i):
    return Ed25519PrivateKey.from_private_bytes(sha256(f'PZ R22-L PUBLIC TEST ONLY {i}'.encode()).digest())
def public(k):
    return k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
key=signer(0)
packages=[(R.parent/p).read_bytes() for p in ('r22h/network-sdk.bin','r22j/network-sdk-v1.1.bin')]
def packet(i):
    p=packages[i]
    msg=b'PZREL001'+public(key)+i.to_bytes(4,'little')+len(p).to_bytes(4,'little')+sha256(p).digest()
    return msg+key.sign(msg)+p
if __name__=='__main__':
    print(public(key).hex())
    for i in range(2):
        (R/f'v{i}.manifest').write_bytes(packet(i)[:144])
