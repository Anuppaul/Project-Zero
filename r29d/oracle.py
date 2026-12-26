"""Independent public lab root/release keyring, anchor and state oracle.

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

KR_MAGIC = b'PZDBKR03'
KR_BODY = 240
KR_SIGNATURE = 64
KR_N = KR_BODY + KR_SIGNATURE
KR_SLOTS = 4
KR_SLOT = 48
KR_SLOT_BASE = 48
SLOT_EMPTY = 0
SLOT_ACTIVE = 1
SLOT_REVOKED = 2

AN_MAGIC = b'PZDBAN02'
AN_BODY = 128
AN_SIGNATURE = 64
AN_N = AN_BODY + AN_SIGNATURE
AN_SEQ = 8
AN_PARENT = 16
AN_ANCHOR = 32
AN_KR_GEN = 48
AN_KR_HASH = 56
AN_ST_GEN = 88
AN_ST_HASH = 96

STATE_MAGIC = b'PZDBAC06'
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


def keyring_body(parent, anchor, generation, entries, magic=KR_MAGIC,
                 parent_dev=None, parent_ino=None,
                 anchor_dev=None, anchor_ino=None):
    st = parent.stat()
    pdev = st.st_dev if parent_dev is None else parent_dev
    pino = st.st_ino if parent_dev is not None or parent_ino is not None else st.st_ino
    if parent_ino is not None:
        pino = parent_ino
    ast = anchor.stat()
    adev = ast.st_dev if anchor_dev is None else anchor_dev
    aino = ast.st_ino if anchor_ino is None else anchor_ino
    body = magic + struct.pack('<QQQQQ', generation, pdev, pino, adev, aino)
    for ident, status, pub in _pad_entries(entries):
        body += struct.pack('<QQ', ident, status) + pub
    assert len(body) == KR_BODY, len(body)
    return body


def keyring_record(parent, anchor, generation, entries, **kw):
    return sign_root(keyring_body(parent, anchor, generation, entries, **kw))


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
    generation, pdev, pino, adev, aino = struct.unpack_from(
        '<QQQQQ', record, 8)
    slots = []
    for i in range(KR_SLOTS):
        off = KR_SLOT_BASE + i * KR_SLOT
        ident, status = struct.unpack_from('<QQ', record, off)
        pub = record[off + 16:off + 48]
        slots.append((ident, status, pub))
    return generation, pdev, pino, adev, aino, slots


def keyring_map(record):
    _, _, _, _, _, slots = parse_keyring(record)
    return {ident: (status, pub) for ident, status, pub in slots
            if status != SLOT_EMPTY}


def anchor_body(parent, anchor, sequence, keyring, state=None, magic=AN_MAGIC,
                parent_dev=None, parent_ino=None,
                anchor_dev=None, anchor_ino=None, keyring_generation=None,
                state_generation=None, state_hash=None):
    if len(keyring) != KR_N:
        raise ValueError('keyring record length')
    st = parent.stat()
    pdev = st.st_dev if parent_dev is None else parent_dev
    pino = st.st_ino if parent_ino is None else parent_ino
    ast = anchor.stat()
    adev = ast.st_dev if anchor_dev is None else anchor_dev
    aino = ast.st_ino if anchor_ino is None else anchor_ino
    kgen = struct.unpack_from('<Q', keyring, 8)[0] \
        if keyring_generation is None else keyring_generation
    if state is not None:
        if len(state) != STATE_N:
            raise ValueError('state record length')
        sgen = struct.unpack_from('<Q', state, 8)[0] \
            if state_generation is None else state_generation
        shash = hashlib.sha256(state).digest() \
            if state_hash is None else state_hash
    else:
        sgen = 0 if state_generation is None else state_generation
        shash = bytes(32) if state_hash is None else state_hash
    body = (magic + struct.pack('<QQQQQ', sequence, pdev, pino, adev, aino) +
            struct.pack('<Q', kgen) + hashlib.sha256(keyring).digest() +
            struct.pack('<Q', sgen) + shash)
    assert len(body) == AN_BODY, len(body)
    return body


def anchor_record(parent, anchor, sequence, keyring, **kw):
    return sign_root(anchor_body(parent, anchor, sequence, keyring, **kw))


def verify_anchor(record, keyring=None, state=None):
    if len(record) != AN_N or record[:8] != AN_MAGIC:
        return False
    try:
        Ed25519PublicKey.from_public_bytes(ROOT_PUBKEY).verify(
            record[AN_BODY:], record[:AN_BODY])
    except InvalidSignature:
        return False
    if keyring is not None:
        if len(keyring) != KR_N:
            return False
        kgen = struct.unpack_from('<Q', keyring, 8)[0]
        agen = struct.unpack_from('<Q', record, AN_KR_GEN)[0]
        if agen != kgen:
            return False
        if record[AN_KR_HASH:AN_KR_HASH + 32] != hashlib.sha256(keyring).digest():
            return False
        if state is None:
            if struct.unpack_from('<Q', record, AN_ST_GEN)[0] != 0:
                return False
            if record[AN_ST_HASH:AN_ST_HASH + 32] != bytes(32):
                return False
    if state is not None:
        if len(state) != STATE_N:
            return False
        if struct.unpack_from('<Q', record, AN_ST_GEN)[0] != \
                struct.unpack_from('<Q', state, 8)[0]:
            return False
        if record[AN_ST_HASH:AN_ST_HASH + 32] != hashlib.sha256(state).digest():
            return False
    return True


def parse_anchor(record):
    assert verify_anchor(record)
    sequence, pdev, pino, adev, aino, kgen = struct.unpack_from(
        '<QQQQQQ', record, 8)
    stgen = struct.unpack_from('<Q', record, AN_ST_GEN)[0]
    return (sequence, pdev, pino, adev, aino, kgen,
            record[AN_KR_HASH:AN_KR_HASH + 32], stgen,
            record[AN_ST_HASH:AN_ST_HASH + 32])


def state_body(parent, generation, key_id, current_slot, previous_slot,
               magic=STATE_MAGIC, parent_dev=None, parent_ino=None):
    st = parent.stat()
    pdev = st.st_dev if parent_dev is None else parent_dev
    pino = st.st_ino if parent_dev is not None or parent_ino is not None else st.st_ino
    if parent_ino is not None:
        pino = parent_ino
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
    elif len(data) == AN_N:
        result = verify_anchor(data)
    elif len(data) == STATE_N:
        sys.exit(2)
    else:
        parent = __import__('pathlib').Path('.')
        keyring = keyring_record(parent, parent, 1,
                                 [(1, SLOT_ACTIVE, release_public('A'))])
        record = anchor_record(parent, parent, 1, keyring)
        result = verify_anchor(record, keyring)
    sys.exit(0 if result else 1)
