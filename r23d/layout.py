"""Literal AMD64 bytes and ELF packing. Reuses R22-L Image and ELF layout."""
from pathlib import Path
import hashlib,struct,sys
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22l'))
from layout import Image,pack

KEY=bytes.fromhex('e907e7a769483ff99ee47e9e7b23e557050248fdc3e998ef8b45003190ff94a9')
PINS=(
    ('r23a/profile.json',10116,'313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f'),
    ('r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz',41012,'d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f'),
    ('r23b/verify-profile',4877,'467aa8a2784e2f769ce98f0af1f31524740b2cd83e75a44240a1d18fe923535d'),
    ('r23c/launch-static',3065,'a64cd8b59d5227157433d0abc47a5c5fe5a9a8237779fbc1183f409acb2c719a'),
)
def imm(n):return pack('I',n).hex()
def verifier():
    a=Image();h,j,L=a.h,a.rel,a.mark
    h('53 4154 4155 4883ec20 4889fb 4989d4')
    h('4881fe'+imm(59326));j('0f85','bad')
    h('4885db');j('0f84','bad')
    h('4d85e4');j('0f84','bad')
    h('4889d8 4801f0');j('0f82','bad')
    j('4c8d2d','allowed')
    h('4c89ee 4889df b9c0000000 fc f3a6');j('0f85','bad')
    # signature at 192, signed header at 0, pinned public key at allowed+16
    h('488dbbc0000000 4889de bac0000000 498d4d10 41ffd4 85c0');j('0f85','bad')
    off=256
    for i,(path,size,digest) in enumerate(PINS):
        b=(R.parent/path).read_bytes()
        assert len(b)==size and hashlib.sha256(b).hexdigest()==digest
        h('488dbb'+imm(off)+' be'+imm(size)+' 4889e2');j('e8','sha')
        h('85c0');j('0f85','bad')
        h('4889e7 498db5'+imm(52+i*36)+' b920000000 fc f3a6');j('0f85','bad')
        off+=size
    assert off==59326
    h('31c0');j('e9','done')
    L('bad');h('b801000000')
    L('done');h('4883c420 415d 415c 5b c3')
    L('allowed')
    a.b.extend(b'PZSDK001'+pack('II',1,0x10000)+KEY)
    for _,size,digest in PINS:a.b.extend(pack('I',size)+bytes.fromhex(digest))
    L('sha')
    sha=(R.parent/'r22i/sha256.bin').read_bytes()
    assert hashlib.sha256(sha).hexdigest()=='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000'
    a.b.extend(sha)
    return a.finish()

def executable(raw):
    base=0x400000
    a=Image()
    h,j,L=a.h,a.rel,a.mark
    a.b.extend(bytes(64+7*56))
    L('interp');a.b.extend(b'/lib64/ld-linux-x86-64.so.2\0')
    L('start')
    j('ff15','init');h('85c0');j('0f88','io')
    h('4881ecc0e70000 4989e4 41bdbfe70000')
    L('read');h('31c0 31ff 4c89e6 4489ea 0f05 4883f8fc');j('0f84','read')
    h('4885c0');j('0f88','io');j('0f84','eof')
    h('4901c4 4129c5');j('0f85','read')
    L('reject');h('bf01000000');j('e9','exit')
    L('eof');h('4183fd01');j('0f85','reject')
    h('4889e7 bebee70000');j('488b15','verify');j('e8','raw')
    h('89c7');j('e9','exit')
    L('io');h('bf02000000')
    L('exit');h('b83c000000 0f05 0f0b')
    L('raw');a.b.extend(raw)
    names=b'\0libsodium.so.23\0sodium_init\0crypto_sign_verify_detached\0'
    L('str');a.b.extend(names)
    L('sym');a.b.extend(bytes(24))
    for n in (b'sodium_init',b'crypto_sign_verify_detached'):
        a.b.extend(pack('IBBHQQ',names.index(n),18,0,0,0,0))
    L('hash');a.b.extend(pack('6I',1,3,1,0,2,0))
    L('rela')
    for i in (1,2):a.b.extend(pack('QQq',base+4096+8*(i-1),(i<<32)|6,0))
    assert len(a.b)<4096
    a.b.extend(bytes(4096-len(a.b)))
    L('init');a.b.extend(bytes(8))
    L('verify');a.b.extend(bytes(8))
    L('dyn')
    at=lambda n:base+a.labels[n]
    for tag,val in [(1,1),(4,at('hash')),(5,at('str')),(6,at('sym')),(10,len(names)),(11,24),(7,at('rela')),(8,48),(9,24),(0,0)]:
        a.b.extend(pack('QQ',tag,val))
    header=pack('16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01',2,62,1,at('start'),64,0,0,64,56,7,0,0,0)
    for t,f,o,n,align in [(6,4,64,392,8),(3,4,456,28,1),(1,5,0,4096,4096),(1,6,4096,176,4096),(2,6,4112,160,8),(0x6474e552,4,4096,176,1),(0x6474e551,6,0,0,16)]:
        header+=pack('IIQQQQQQ',t,f,o,base+o,base+o,n,n,align)
    a.b[:456]=header
    return a.finish()

if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else R
    raw=verifier()
    for name,b in [('verify-release.bin',raw),('verify-release',executable(raw))]:
        (out/name).write_bytes(b)
        (out/(name+'.hex')).write_text(b.hex(' ')+'\n')
        print(name,len(b))
    (out/'verify-release').chmod(0o755)
