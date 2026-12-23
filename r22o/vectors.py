"""Public deterministic transition key; NOT production trust."""
import hashlib,struct,pathlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
R=pathlib.Path(__file__).resolve().parent
P=R.parent
def signer(i=0):
 return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(f'PZ R22-O PUBLIC TRANSITION TEST ONLY {i}'.encode()).digest())
key=signer()
PUBLIC=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
RELEASES=tuple((P/f'r22l/v{i}.manifest').read_bytes()+(P/p).read_bytes() for i,p in enumerate(('r22h/network-sdk.bin','r22j/network-sdk-v1.1.bin')))
def ticket(seq,old,new,*,signing_key=key,release=None,magic=b'PZTRN001'):
 msg=struct.pack('<8sQII',magic,seq,old,new)
 return msg+signing_key.sign(msg)+(RELEASES[new] if release is None else release)
if __name__=='__main__':
 print(PUBLIC.hex())
