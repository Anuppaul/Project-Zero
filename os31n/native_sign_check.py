"""External exact native signing cross-check. No keys are shipped or logged."""
import argparse,ctypes as C,json,time
from pathlib import Path
from crypto_check import build
from fixture_tool import images,HERE
from cryptography.hazmat.primitives import serialization,hashes
from cryptography.hazmat.primitives.asymmetric import rsa,padding
def check(directory=None):
    mem,f=build()
    if directory:
        keys=[serialization.load_pem_private_key((directory/str(i)).read_bytes(),password=None) for i in range(3)]
        data=json.loads((HERE/'public_fixtures.json').read_text())
        cases=[(keys[0],r[:128],r[128:384]) for r in map(bytes.fromhex,data['trust_records'])]
        cases += [(key,img,bytes.fromhex(sig)) for key,img,sig in zip(keys[1:],images(),data['release_signatures'])]
    else:
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        cases=[(key,msg,key.sign(msg,padding.PKCS1v15(),hashes.SHA256())[::-1]) for msg in (b'',b'Project Zero R31-N',images()[0])]
    for i,(key,message,expected) in enumerate(cases):
        p=key.private_numbers();n=p.public_numbers.n.to_bytes(256,'little')
        assert p.public_numbers.e==65537
        private=C.create_string_buffer(p.d.to_bytes(256,'little'),256)
        out=C.create_string_buffer(256)
        started=time.monotonic()
        try:
            assert f['n_sign'](message,len(message),private,n,out)==0
            assert out.raw==expected
            key.public_key().verify(out.raw[::-1],message,padding.PKCS1v15(),hashes.SHA256())
            print('native sign exact/reference verify',i,len(message),'bytes',round(time.monotonic()-started,3),'s PASS',flush=True)
        finally:
            C.memset(private,0,256)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private-dir',type=Path)
    check(p.parse_args().private_dir)
