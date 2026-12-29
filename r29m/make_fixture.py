"""PUBLIC laboratory fixture only. Never use this reproducible seed in production."""
import hashlib,sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from manifest import PUB,profile
SEED=b"Project Zero R29-M PUBLIC LAB DISTRIBUTION ROOT ONLY"
def signer():return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(SEED).digest())
def make():
    k=signer()
    assert k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)==PUB
    body,_=profile()
    return body+k.sign(body)
if __name__=="__main__":
    Path(sys.argv[1]).write_bytes(make())
