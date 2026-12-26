"""Independent public lab root/release Ed25519 keyring and state oracle.

External Python verification only. Every seed below is a publicly reproducible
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

KR_MAGIC = b'PZDBKR01'
KR_BODY = 224
KR_SIGNATURE = 64
KR_N = KR_BODY + KR_SIGNATURE
KR_SLOTS = 4
KR_SLOT = 48
SLOT_EMPTY = 0
SLOT_ACTIVE = 1
SLOT_REVOKED = 2

STATE_MAGIC = b'PZDBAC04'
STATE_BODY = 152
STATE_SIGNATURE = 64
STATE_N = STATE_BODY + STATE_SIGNATURE

ROOT_PUBKEY = bytes.fromhex(
    '4d6a639f72645cfd8621cf9d0e7c980a0c922e10e14fe41bbb93ab05fc100327')
ROOT_SEED = b'Project Zero R29-B PUBLIC LAB ROOT ONLY'
RELEASE_SEEDS = {
    'A': b'Project Zero R29-B PUBLIC LAB RELEASE A ONLY',
    'B': b'Project Zero R29-B PUBLIC LAB RELEASE B ONLY',
    'C': b'Project Zero R29-B PUBLIC LAB RELEASE C ONLY',
}


def _signer(seed):
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(seed).digest())


def root_signer():
    return _signer(ROOT_SEED)


def release_signer(name):
    return _signer(RELEASE_SEEDS[name])


def public(key):
    return key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


assert public(root_signer()) == ROOT_PUBKEY


def release_public(name):
    return public(release_signer(name))


def sign(body, key):
    return body + key.sign(body)


def sign_root(body):
    return sign(body, root_signer())


def _pad_entries(entries):
    out = []
    for item in entries:
        if isinstance(item, dict):
            ident = int(item['id'])
            status = int(item['status'])
            pub = bytes(item['pubkey'])
        else:
            ident, status, pub = item
            ident = int(ident)
            status = int(status)
            pub = bytes(pub)
        assert len(pub) == 32
        out.append((ident, status, pub))
    assert len(out) <= KR_SLOTS, len(out)
    out += [(0, SLOT_EMPTY, bytes(32))] * (KR_SLOTS - len(out))
    return out


def keyring_body(parent, generation, entries, magic=KR_MAGIC,
                 parent_dev=None, parent_ino=None):
    st = parent.stat()
    pdev = st.st_dev if parent_dev is None else parent_dev
    pino = st.st_ino if parent_ino is None else parent_ino
    body = magic + struct.pack('<QQQ', generation, pdev, pino)
    for ident, status, pub in _pad_entries(entries):
        body += struct.pack('<QQ', ident, status) + pub
    assert len(body) == KR_BODY, len(body)
    return body


def keyring_record(parent, generation, entries, **kw):
    return sign_root(keyring_body(parent, generation, entries, **kw))


def verify_keyring(record):
    if len(record) != KR_N or record[:8] != KR_MAGIC:
        return False
    try:
        Ed25519PublicKey.from_public_bytes(ROOT_PUBKEY).verify(
            record[KR_BODY:], record[:KR_BODY])
    except InvalidSignature:
        return False
    return True


def parse_keyring(record):
    assert verify_keyring(record)
    generation, pdev, pino = struct.unpack_from('<QQQ', record, 8)
    slots = []
    for i in range(KR_SLOTS):
        off = 32 + i * KR_SLOT
        ident, status = struct.unpack_from('<QQ', record, off)
        pub = record[off + 16:off + 48]
        slots.append((ident, status, pub))
    return generation, pdev, pino, slots


def keyring_map(record):
    _, _, _, slots = parse_keyring(record)
    return {ident: (status, pub) for ident, status, pub in slots
            if status != SLOT_EMPTY}


def state_body(parent, generation, key_id, current_slot, previous_slot,
               magic=STATE_MAGIC, parent_dev=None, parent_ino=None):
    st = parent.stat()
    pdev = st.st_dev if parent_dev is None else parent_dev
    pino = st.st_ino if parent_ino is None else parent_ino
    body = (magic + struct.pack('<QQ', generation, key_id) +
            current_slot[:8] + struct.pack('<QQ', pdev, pino) +
            current_slot[8:] + previous_slot)
    assert len(body) == STATE_BODY, len(body)
    return body


def state_record(parent, generation, key_id, key, current_slot, previous_slot=bytes(56), **kw):
    return sign(state_body(parent, generation, key_id, current_slot,
                           previous_slot, **kw), key)


def verify_state(record, keyring):
    if len(record) != STATE_N or record[:8] != STATE_MAGIC:
        return False
    if not verify_keyring(keyring):
        return False
    key_id = struct.unpack_from('<Q', record, 16)[0]
    keys = keyring_map(keyring)
    if key_id not in keys:
        return False
    status, pub = keys[key_id]
    if status != SLOT_ACTIVE:
        return False
    try:
        Ed25519PublicKey.from_public_bytes(pub).verify(
            record[STATE_BODY:], record[:STATE_BODY])
    except InvalidSignature:
        return False
    return True


if __name__ == '__main__':
    import sys
    data = sys.stdin.buffer.read()
    if len(data) == KR_N:
        result = verify_keyring(data)
    elif len(data) == STATE_N:
        sys.exit(2)
    else:
        body = STATE_MAGIC + struct.pack('<QQ', 1, 1) + bytes(STATE_BODY - 24)
        pub = public(release_signer('A'))
        keyring = keyring_record(__import__('pathlib').Path('.'), 1,
                                 [(1, SLOT_ACTIVE, pub)])
        result = verify_state(sign(body, release_signer('A')), keyring)
    sys.exit(0 if result else 1)
