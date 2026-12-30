"""Host-only key generation/reference verification; private keys never shipped.
Public fixtures cover two frozen release files and three root-signed policy
records. Fresh fixture generation uses the native signer; host cryptography
verifies every output independently. Exact historical fixture cross-check is separate.
"""
from pathlib import Path
import argparse, ctypes, hashlib, json, os, struct
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
def images():
    return [(ROOT/'os31k/BOOTX64.EFI').read_bytes(),(ROOT/'os31l/RESIDENT-L.EFI').read_bytes()]
def generate(private_dir, output):
    private_dir.mkdir(mode=0o700, parents=True, exist_ok=False)
    keys=[rsa.generate_private_key(public_exponent=65537,key_size=2048) for _ in range(3)]
    for i,key in enumerate(keys):
        data=key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
        fd=os.open(private_dir/str(i),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as f:f.write(data)
    moduli=[key.public_key().public_numbers().n.to_bytes(256,'little') for key in keys]
    # External harness enters the actual native signer. Key generation and
    # independent verification intentionally use host cryptography tooling.
    from crypto_check import build
    mapping,functions=build()
    def sign(key,data):
        priv=key.private_numbers()
        exponent=ctypes.create_string_buffer(priv.d.to_bytes(256,'little'),256)
        modulus=priv.public_numbers.n.to_bytes(256,'little')
        out=ctypes.create_string_buffer(256)
        try:
            assert functions['n_sign'](data,len(data),exponent,modulus,out)==0
            key.public_key().verify(out.raw[::-1],data,padding.PKCS1v15(),hashes.SHA256())
            return out.raw
        finally:
            ctypes.memset(exponent,0,256)
    fingerprints=b''.join(hashlib.sha256(x).digest() for x in moduli[1:])
    records=[]
    for e,m,p in [(1,1,1),(2,3,2),(3,2,2)]:
        header=struct.pack('<8s7Q',b'PZNKEY01',e,m,p,1,2,0,0)+fingerprints
        records.append(header+sign(keys[0],header)+bytes(128))
    imgs=images()
    obj=dict(format='RSA-2048 PKCS1v15 SHA-256 / LE unsigned integers',
             root_modulus=moduli[0].hex(),release_moduli=[x.hex() for x in moduli[1:]],
             release_signatures=[sign(key,img).hex() for key,img in zip(keys[1:],imgs)],
             trust_records=[x.hex() for x in records],
             release_sha256=[hashlib.sha256(x).hexdigest() for x in imgs])
    output.write_text(json.dumps(obj,indent=2)+'\n')
    verify(output)
def verify(output=HERE/'public_fixtures.json'):
    obj=json.loads(output.read_text())
    def pub(mod):return rsa.RSAPublicNumbers(65537,int.from_bytes(bytes.fromhex(mod),'little')).public_key()
    imgs=images()
    assert obj['release_sha256']==[hashlib.sha256(x).hexdigest() for x in imgs]
    for mod,sig,img in zip(obj['release_moduli'],obj['release_signatures'],imgs):
        pub(mod).verify(bytes.fromhex(sig)[::-1],img,padding.PKCS1v15(),hashes.SHA256())
    root=pub(obj['root_modulus'])
    fps=b''.join(hashlib.sha256(bytes.fromhex(x)).digest() for x in obj['release_moduli'])
    for (e,m,p),raw in zip([(1,1,1),(2,3,2),(3,2,2)],obj['trust_records']):
        rec=bytes.fromhex(raw)
        assert len(rec)==512 and rec[:128]==struct.pack('<8s7Q',b'PZNKEY01',e,m,p,1,2,0,0)+fps and rec[384:]==bytes(128)
        root.verify(rec[128:384][::-1],rec[:128],padding.PKCS1v15(),hashes.SHA256())
    print('PASS reference verify: two exact EFI release signatures and three canonical root-signed keyrings')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--private-dir',type=Path);p.add_argument('--output',type=Path,default=HERE/'public_fixtures.json')
    a=p.parse_args()
    if a.private_dir:generate(a.private_dir,a.output)
    else:verify(a.output)
