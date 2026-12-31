"""External functional comparisons against the host providers, W then RX."""
import net39
import crypto,secure39 as sec
import mmap,ctypes as c,hashlib,hmac,os
from cryptography.hazmat.primitives.ciphers.aead import AESCCM
def main():
    a=net39.f.k.Bytes()
    for n in ('tls_ccm','tls_prf'):
        a.l('enter_'+n);a.h('55 4889fd');a.r('e8',n);a.h('5d c3')
    sec.emit(a);crypto.emit(a)
    data=a.finish()
    page=mmap.mmap(-1,len(data),prot=mmap.PROT_READ|mmap.PROT_WRITE)
    page[:]=data
    base=c.addressof(c.c_byte.from_buffer(page))
    assert c.CDLL(None).mprotect(c.c_void_p(base),len(data),5)==0
    fn=c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_void_p,c.c_uint,c.c_uint)
    ccm,prf=[fn(base+a.labels['enter_'+n]-4096) for n in ('tls_ccm','tls_prf')]
    scratch=bytearray(0x3000)
    ptr=(c.c_byte*len(scratch)).from_buffer(scratch)
    for k in [16,36,48,64]:
        for length in (1,47,54,77,96):
            key=os.urandom(k);seed=os.urandom(length)
            scratch[sec.KEY:sec.KEY+64]=key.ljust(64,b'\0')
            scratch[sec.SEED:sec.SEED+length]=seed
            prf(ptr,None,length,0)
            mac=lambda b:hmac.digest(key,b,'sha256')
            assert scratch[sec.OUT:sec.OUT+64]==mac(mac(seed)+seed)+mac(mac(mac(seed))+seed)
    print('PASS TLS PRF 20 inputs against HMAC-SHA256')
    trials=0
    for n in [1,2,12,15,16,17,24,31,32,33,84,128,255,256,257,511,512]:
        key=os.urandom(16);salt=os.urandom(4);seq=b'\0\1'+os.urandom(6)
        scratch[sec.BLOCK:sec.BLOCK+40]=key*2+salt*2
        head=bytes.fromhex('17fefd')+seq
        plain=os.urandom(n)
        for iv in [os.urandom(8),seq]:
            aad=seq+head[:3]+n.to_bytes(2,'big')
            expected=AESCCM(key).encrypt(salt+iv,plain,aad)
            raw=head+(n+24).to_bytes(2,'big')+iv
            buf=c.create_string_buffer(raw+plain+bytes(16))
            assert ccm(ptr,buf,0,n)==0 and buf.raw[:-1]==raw+expected
            assert ccm(ptr,buf,1,n)==0 and buf.raw[21:21+n]==plain
            invalid=raw+expected[:-1]+bytes([expected[-1]^1])
            buf=c.create_string_buffer(invalid)
            assert ccm(ptr,buf,1,n)==-1 and buf.raw[:-1]==invalid
            trials+=1
    assert ccm(ptr,None,0,0)==ccm(ptr,None,0,513)==-1
    print('PASS AES-128-CCM',trials,'seal + open + authentication refusal, two length bounds')
if __name__=='__main__':main()
