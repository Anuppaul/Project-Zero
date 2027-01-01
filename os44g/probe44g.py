"""External Linux test boundary for signed application functions."""
from layout44g import *
import mmap,ctypes as ct
from cryptography.hazmat.primitives.asymmetric import ec,utils
from cryptography.hazmat.primitives import hashes
import hashlib
class Test:
    def __init__(self,emit,entries):
        a=Bytes()
        for label in entries:
            a.l('test_'+label)
            a.h('53 55 4154 4155 4156 4157 4889fd')
            a.r('e8',label)
            a.h('415f 415e 415d 415c 5d 5b c3')
        emit(a)
        buf=a.finish()
        self.code=mmap.mmap(-1,len(buf),prot=3)
        self.code.write(buf)
        p=ct.addressof(ct.c_char.from_buffer(self.code))
        assert ct.CDLL(None).mprotect(ct.c_void_p(p),len(buf),5)==0
        self.mem=mmap.mmap(-1,0x300000,prot=3)
        self.base=ct.addressof(ct.c_char.from_buffer(self.mem))+0x200000
        self.arena=self.mem
        self.mem=memoryview(self.arena)[0x200000:]
        self.f={n:ct.CFUNCTYPE(ct.c_int,ct.c_void_p)(p+a.labels['test_'+n]-a.labels['test_'+entries[0]]) for n in entries}
    def put(self,off,b):self.mem[off:off+len(b)]=b
    def run(self,key):return self.f[key](self.base)
def le(n):return n.to_bytes(32,'little')
def public(k):
    v=k.public_key().public_numbers()
    return le(v.x)+le(v.y)
def audit():
    t=Test(curve,['curve_mul','curve_verify'])
    for i in range(12):
        k=ec.generate_private_key(ec.SECP256R1())
        b=ec.generate_private_key(ec.SECP256R1())
        t.put(SCALAR,le(k.private_numbers().private_value))
        t.put(POINT,public(b))
        assert t.run('curve_mul')==0 and t.mem[ANSWER:ANSWER+32]==k.exchange(ec.ECDH(),b.public_key())[::-1]
        msg=b'Zero Browser'+bytes([i])
        r,s=utils.decode_dss_signature(k.sign(msg,ec.ECDSA(hashes.SHA256())))
        t.put(R,le(r)+le(s)+hashlib.sha256(msg).digest()[::-1]+public(k))
        assert t.run('curve_verify')==0
        t.mem[HASH]^=1
        assert t.run('curve_verify')!=0
    t.put(POINT,bytes(64))
    assert t.run('curve_mul')!=0
    print('PASS P-256 ECDH and ECDSA against independent library, 12 exchanges, 12 signatures, 12 altered messages and invalid point')
if __name__=='__main__':audit()

def check_record():
    from record44g import records,primitives,OPEN,SEQ,SIZE
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    import os
    def emit(a):records(a);primitives(a)
    t=Test(emit,['protect'])
    for length in (0,1,15,16,17,193,2048,16384):
        data=os.urandom(length)
        key=os.urandom(28)
        seq=54
        header=b'\x17\x03\x03'
        header+=(length+16).to_bytes(2,'big')
        nonce=(int.from_bytes(key[16:],'big')^seq).to_bytes(12,'big')
        expected=AESGCM(key[:16]).encrypt(nonce,data,header)
        t.put(RECORD,header+data)
        t.put(CKEY,key);t.put(SKEY,key)
        t.put(SIZE,struct.pack('<IIQ',length,0,seq))
        assert t.run('protect')==0 and t.mem[RECORD+5:RECORD+21+length]==expected,length
        t.put(SIZE,struct.pack('<IIQ',length,1,seq))
        assert t.run('protect')==0 and t.mem[RECORD+5:RECORD+5+length]==data
        t.put(SIZE,struct.pack('<IIQ',length,1,seq))
        t.put(RECORD+5,expected)
        t.mem[RECORD+5+length]^=1
        assert t.run('protect')!=0
    print('PASS eight TLS 1.3 AES-GCM sizes through 16384, send, receive and refusal of changed tags')
