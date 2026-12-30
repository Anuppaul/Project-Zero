"""External host test of literal native cryptography; no production runtime Python."""
import ctypes as C, mmap, hashlib, random, sys, pathlib, time
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'os31-boot'))
from build import Bytes,TEXT
from crypto import emit
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
def build():
    a=Bytes()
    names=('n_sha256','n_verify','nc_modmul','n_private_pow','n_sign')
    for name in names:
        a.l('host_'+name)
        a.h('4883ec28 4c89442420 4989c9 4989d0 4889f2 4889f9')
        a.r('e8',name);a.h('4883c428 c3')
    emit(a,include_signer=True)
    code=a.finish()
    mem=mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE)
    mem.write(code);ptr=C.addressof(C.c_char.from_buffer(mem))
    libc=C.CDLL(None)
    if libc.mprotect(C.c_void_p(ptr),C.c_size_t(len(code)),mmap.PROT_READ|mmap.PROT_EXEC):raise RuntimeError('mprotect')
    funcs={n:C.CFUNCTYPE(C.c_long,C.c_void_p,C.c_uint64,C.c_void_p,C.c_void_p)(ptr+a.labels['host_'+n]-TEXT) for n in names}
    funcs['n_sign']=C.CFUNCTYPE(C.c_long,C.c_void_p,C.c_uint64,C.c_void_p,C.c_void_p,C.c_void_p)(ptr+a.labels['host_n_sign']-TEXT)
    return mem,funcs
def check():
    mem,f=build();rng=random.Random(501)
    for n in [0,1,3,55,56,57,63,64,65,119,120,127,128,1000,1140224]:
        m=rng.randbytes(n);out=C.create_string_buffer(32);ret=f['n_sha256'](m,n,out,None)
        assert ret==0 and out.raw==hashlib.sha256(m).digest(),(n,ret,out.raw.hex(),hashlib.sha256(m).hexdigest())
    print('SHA-256: 15 lengths PASS',flush=True)
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048);p=key.private_numbers();n=p.public_numbers.n
    nb=n.to_bytes(256,'little')
    pairs=[(0,0),(0,n-1),(1,n-1),(n-1,n-1),(n-2,n-3)]+[(rng.randrange(n),rng.randrange(n)) for _ in range(64)]
    for i,(x,y) in enumerate(pairs):
        out=C.create_string_buffer(256)
        # use explicit live buffers for second argument instead of temporary.
        xb=C.create_string_buffer(x.to_bytes(256,'little'));f['nc_modmul'](out,C.addressof(xb),y.to_bytes(256,'little'),nb)
        assert int.from_bytes(out.raw,'little')==x*y%n, i
    print('Modular multiplication: 69 edge/randomized PASS',flush=True)
    for size in (0,128,1140224):
        m=rng.randbytes(size);sig=key.sign(m,padding.PKCS1v15(),hashes.SHA256())[::-1]
        t=time.monotonic()
        ret=f['n_verify'](m,len(m),sig,nb)
        assert ret==0,(size,ret)
        bad=bytearray(sig);bad[5]^=1
        assert f['n_verify'](m,len(m),bytes(bad),nb)==-74
        assert f['n_verify'](m,len(m),nb,nb)==-74
        assert f['n_verify'](m,len(m),bytes(256),nb)==-74
        assert f['n_verify'](m+b'X',len(m)+1,sig,nb)==-74
        assert f['n_verify'](m,len(m),sig,bytes(256))==-74
        even=(n-1).to_bytes(256,'little'); assert f['n_verify'](m,len(m),sig,even)==-74
        # Incorrect PKCS#1 padding with mathematically valid RSA representative.
        digest=hashlib.sha256(m).digest()
        from crypto import DER
        em=bytearray(b'\0\1'+bytes([255])*202+b'\0'+DER+digest)
        assert len(em)==256
        for off in (1,2,100,204,205,255):
            altered=em.copy();altered[off]^=1
            bad_sig=pow(int.from_bytes(altered,'big'),p.d,n).to_bytes(256,'little')
            assert f['n_verify'](m,len(m),bad_sig,nb)==-74,off
        print('RSA-2048 positive/negative size',size,'PASS',round(time.monotonic()-t,3),flush=True)
if __name__=='__main__':check()
