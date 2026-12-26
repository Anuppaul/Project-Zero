"""Independent public lab Ed25519 signer and state-record oracle.

External Python verification only. The seed below is a publicly reproducible
laboratory test identity, not production authority or a private deployment key.
"""
import hashlib
import struct

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

MAGIC = b'PZDBAC03'
BODY = 144
SIGNATURE = 64
N = BODY + SIGNATURE
# Public lab test key only; embedded in the native verifier.
PUBKEY = bytes.fromhex('7016dbb47a6bfa41380e6a4c70ed8978b38d8ce7fc36ff227288868ecd00c80e')
SEED = b'Project Zero R29-A PUBLIC LAB TEST ONLY'


def signer(seed=SEED):
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(seed).digest())


def public(key):
    return key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


assert public(signer()) == PUBKEY


def sign(body, key=None):
    assert len(body) == BODY
    return body + (signer() if key is None else key).sign(body)


def verify(record):
    if len(record) != N or record[:8] != MAGIC:
        return False
    try:
        Ed25519PublicKey.from_public_bytes(PUBKEY).verify(
            record[BODY:], record[:BODY])
    except InvalidSignature:
        return False
    return True


def record(parent, generation, current_slot, previous_slot,
           magic=MAGIC, parent_dev=None, parent_ino=None, key=None):
    st = parent.stat()
    body = (magic + struct.pack('<Q', generation) +
            current_slot[:8] +
            struct.pack('<QQ',
                        st.st_dev if parent_dev is None else parent_dev,
                        st.st_ino if parent_ino is None else parent_ino) +
            current_slot[8:] + previous_slot)
    assert len(body) == BODY, len(body)
    return sign(body, key)


if __name__ == '__main__':
    import sys
    data = sys.stdin.buffer.read()
    if data:
        result = verify(data)
    else:
        key = signer()
        body = MAGIC + struct.pack('<Q', 1) + bytes(BODY - 16)
        result = verify(sign(body, key))
    sys.exit(0 if result else 1)
