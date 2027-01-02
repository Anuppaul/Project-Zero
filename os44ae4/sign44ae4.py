"""External, disposable lab signer and public package reproduction."""
import json
from application44ae4 import HERE, dist, message

NAME = 'browser.pzapp'
PUBLIC = HERE/'public.json'


def records(keys, ro=None):
    return {'keys0001': (0, dist.policy(keys, 1, 1, 0)),
            'keys0002': (0, dist.policy(keys, 2, 2, 0)),
            NAME: (2, message(ro))}


def issue(ro=None):
    private = {i: dist.rsa.generate_private_key(public_exponent=65537, key_size=2048)
               for i in (0, 2)}
    keys = [bytes.fromhex(x) for x in json.loads(dist.PUBLIC.read_text())['keys'][:3]]
    for i, k in private.items():
        keys[i] = k.public_key().public_numbers().n.to_bytes(256, 'little')
    sig = {name: private[i].sign(payload, dist.padding.PKCS1v15(), dist.hashes.SHA256())[::-1].hex()
           for name, (i, payload) in records(keys, ro).items()}
    return {'keys': [k.hex() for k in keys], 'signatures': sig}


def verify(obj, ro=None):
    keys = [bytes.fromhex(k) for k in obj['keys']]
    ps = {}
    for name, (i, payload) in records(keys, ro).items():
        key = dist.rsa.RSAPublicNumbers(65537, int.from_bytes(keys[i], 'little')).public_key()
        sig = bytes.fromhex(obj['signatures'][name])
        key.verify(sig[::-1], payload, dist.padding.PKCS1v15(), dist.hashes.SHA256())
        ps[name] = payload+sig
    from application44ae4 import program,packet,SPLIT
    from extent44ae4 import unpack
    ps[NAME]+=packet(program()[SPLIT:])
    assert unpack(ps[NAME])==program()
    return keys[0], ps


def release():
    root, ps = verify(json.loads(PUBLIC.read_text()))
    assert ps[NAME] == (HERE/NAME).read_bytes()
    return root, ps


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--issue']:
        obj = issue()
        _, ps = verify(obj)
        with PUBLIC.open('x') as f:
            json.dump(obj, f, indent=2)
            f.write('\n')
        with (HERE/NAME).open('xb') as f:
            f.write(ps[NAME])
    import hashlib
    print('Verified', NAME, hashlib.sha256(release()[1][NAME]).hexdigest())
