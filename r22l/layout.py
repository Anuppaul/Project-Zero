"""Literal x86-64 bytes, rel32 fixups and ELF data packing only."""
from pathlib import Path
import struct,sys
R=Path(__file__).resolve().parent
KEY=bytes.fromhex('ea5f579947546714c9fda50a9a9560bcba2735260f0dc89a434349da49756f7d')
PINS=['a6c3d2b09f394f52b06ba9b422c570506c627a3c4a6f06b2e84a8fb6da85d290',
      'f05bb7c70dd09cab494415b4d87d36ff6ea9ff3ed3e68e3370de33ef5a862cd6']
pack=lambda fmt,*v:struct.pack('<'+fmt,*v)
class Image:
    def __init__(self):
        self.b=bytearray()
        self.labels={}
        self.fix=[]
    def h(self,s):self.b.extend(bytes.fromhex(s))
    def mark(self,name):self.labels[name]=len(self.b)
    def rel(self,s,name):
        self.h(s)
        self.fix.append((len(self.b),name))
        self.b.extend(bytes(4))
    def finish(self):
        for off,name in self.fix:
            self.b[off:off+4]=pack('i',self.labels[name]-off-4)
        return bytes(self.b)

def verifier():
    a=Image()
    h,j,L=a.h,a.rel,a.mark
    # (packet, size, trusted sodium callback). Return 0 for approval, 1 otherwise.
    h('53 4154 4155 4883ec20 4889fb 4989d4')
    h('4881fe4f190000');j('0f85','bad')
    h('4885db');j('0f84','bad')
    h('4d85e4');j('0f84','bad')
    h('4889d8 4801f0');j('0f82','bad')
    h('8b4328 83f801');j('0f87','bad')
    h('6bc050');j('4c8d2d','allowed');h('4901c5')
    h('4c89ee 4889df b950000000 fc f3a6');j('0f85','bad')
    # verify_detached(signature, message, length, trusted key)
    h('488d7b50 4889de ba50000000 498d4d08 41ffd4 85c0');j('0f85','bad')
    h('488dbb90000000 bebf180000 4889e2');j('e8','sha')
    h('85c0');j('0f85','bad')
    h('4889e7 498d7530 b920000000 fc f3a6');j('0f85','bad')
    h('31c0');j('e9','done')
    L('bad');h('b801000000')
    L('done');h('4883c420 415d 415c 5b c3')
    L('allowed')
    for i,pin in enumerate(PINS):
        a.b.extend(b'PZREL001'+KEY+pack('II',i,6335)+bytes.fromhex(pin))
    L('sha');a.b.extend((R.parent/'r22i/sha256.bin').read_bytes())
    return a.finish()

def executable(raw):
    base=0x400000
    a=Image()
    h,j,L=a.h,a.rel,a.mark
    a.b.extend(bytes(64+7*56))
    L('interp');a.b.extend(b'/lib64/ld-linux-x86-64.so.2\0')
    L('start')
    j('ff15','init');h('85c0');j('0f88','io')
    h('4881ec60190000 4989e4 41bd50190000')
    L('read');h('31c0 31ff 4c89e6 4489ea 0f05 4883f8fc');j('0f84','read')
    h('4885c0');j('0f88','io');j('0f84','eof')
    h('4901c4 4129c5');j('0f85','read')
    L('reject');h('bf01000000');j('e9','exit')
    L('eof');h('4183fd01');j('0f85','reject')
    h('4889e7 be4f190000');j('488b15','verify');j('e8','raw')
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
    for name,b in [('verify.bin',raw),('verify',executable(raw))]:
        (out/name).write_bytes(b)
        (out/(name+'.hex')).write_text(b.hex(' ')+'\n')
        print(name,len(b))
    (out/'verify').chmod(0o755)
