"""External deterministic PUBLIC TEST signing oracle. Never use these keys for production."""
import hashlib,struct,pathlib,sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
R=pathlib.Path(__file__).resolve().parent
import importlib.util
spec=importlib.util.spec_from_file_location('o_vectors',R.parent/'r22o/vectors.py')
o=importlib.util.module_from_spec(spec);spec.loader.exec_module(o);transition=o.ticket

def material(label):
 seed=hashlib.sha256(('PZ R22-Q PUBLIC TEST ONLY '+label).encode()).digest()
 key=Ed25519PrivateKey.from_private_bytes(seed)
 pub=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
 return key,pub,seed+pub
AUTH,AUTH_PUB,_=material('deployment authorization')
SERVER,SERVER_PUB,SERVER_SK=material('authority response')
DEP=(b'PZ-DEPLOYMENT-A!',b'PZ-DEPLOYMENT-B!')
assert all(len(d)==16 for d in DEP)
REC=6567;SIGNED=6599;TICKET=6663;WIRE=6695;RESP_MSG=6631
def advance(dep,record,key=AUTH):
 m=b'PZANCQ01'+DEP[dep]+struct.pack('<Q',1)+record
 assert len(m)==SIGNED
 return m+key.sign(m)
def query(dep,nonce):return b'PZANCQ01'+DEP[dep]+bytes(TICKET-24)+nonce
def response(dep,nonce,status,record,key=SERVER):
 m=b'PZANCR01'+DEP[dep]+nonce+struct.pack('<Q',status)+record
 assert len(m)==RESP_MSG
 return m+key.sign(m)
if __name__=='__main__':print(AUTH_PUB.hex(),SERVER_PUB.hex())
