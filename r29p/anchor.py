"""External public-lab anchor record packing; not production signing authority."""
import hashlib,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r29o"))
from policy import make,manifest,P_N
A_BODY=144;A_N=208
A_PUB=bytes.fromhex("fd7a5e8068771dd4b2c501d4687b6f50a9c92c7ab6a55ce5b8b89e3f8083c483")
def sha(b):return hashlib.sha256(b).digest()
def anchor_signer():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    return Ed25519PrivateKey.from_private_bytes(sha(b"Project Zero R29-P PUBLIC LAB ANCHOR ROOT ONLY"))
def make_anchor(trust,anchor,policy,previous=None):
    from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
    assert len(policy)==P_N and (previous is None or len(previous)==A_N)
    t=trust.stat();a=anchor.stat()
    epoch,floor,ceiling=struct.unpack_from("<QQQ",policy,16)
    body=struct.pack("<8sIIQQQQQ32sQQ32sQ",b"PZDAN001",1,A_BODY,epoch,t.st_dev,t.st_ino,a.st_dev,a.st_ino,sha(policy),floor,ceiling,sha(previous) if previous else bytes(32),0)
    k=anchor_signer();assert len(body)==A_BODY and k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)==A_PUB
    return body+k.sign(body)
