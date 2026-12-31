"""Two unlisted identities, one unchanged native manager and whole 8 KiB RX."""
from pathlib import Path
import importlib.util,json,struct,sys,hashlib
spec=importlib.util.spec_from_file_location('r33d_check',Path(__file__).with_name('vm_check.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
FILE=Path(__file__).with_name('boundary.json')
def messages(keys):
    from fixtures import package
    yield 0,struct.pack('<8s3Q',b'PZKEY004',1,1,0).ljust(256,b'\0')+keys[1]+bytes(1792)
    for identity in (0x4f62d831,0xf249a711):
        msg=bytearray(package(identity,7,5,1,47))
        code=msg[256:8448];length=struct.unpack_from('<I',msg,20)[0]
        tail=code[4608:length];start=8192-len(tail)
        code[4608:]=bytes(8192-4608)
        code[start:]=tail
        struct.pack_into('<i',code,48,start-52)
        msg[256:8448]=code
        struct.pack_into('<I',msg,20,8192)
        yield 1,bytes(msg)
def create():
    private=[rsa.generate_private_key(public_exponent=65537,key_size=2048) for _ in range(2)]
    keys=[k.public_key().public_numbers().n.to_bytes(256,'little') for k in private]
    sigs=[private[k].sign(msg,padding.PKCS1v15(),hashes.SHA256())[::-1].hex() for k,msg in messages(keys)]
    with FILE.open('x') as f:json.dump(dict(keys=[k.hex() for k in keys],signatures=sigs),f,indent=2);f.write('\n')
def main():
    raw=json.loads(FILE.read_text());keys=list(map(bytes.fromhex,raw['keys']))
    efi,_=m.image(keys[0],'discover')
    for (k,msg),sig in zip(messages(keys),raw['signatures'],strict=True):
        sig=bytes.fromhex(sig)
        rsa.RSAPublicNumbers(65537,int.from_bytes(keys[k],'little')).public_key().verify(sig[::-1],msg,padding.PKCS1v15(),hashes.SHA256())
        if not k:policy=msg+sig;continue
        assert msg[12:16] not in efi and msg not in efi
        ps={'keys0001':policy,'incoming':msg+sig}
        m.run(keys[0],ps,m.medium('discover',ps),'discover',{2:'incoming'})
        print('PASS runtime discovery',hex(struct.unpack_from('<I',msg,12)[0]),'8192 RX bytes, unchanged EFI',hashlib.sha256(efi).hexdigest())
if __name__=='__main__':
    if '--create' in sys.argv:create()
    main()
