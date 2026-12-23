"""Direct staged pair helper with guarded input spans and independent seeds."""
import pathlib,mmap,ctypes as C,struct,random
R=pathlib.Path(__file__).resolve().parent
from hash_probe import oracle
libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];libc.mprotect.restype=C.c_int
raw=(R/'pair-server').read_bytes();m=mmap.mmap(-1,len(raw),prot=3);m.write(raw);base=C.addressof(C.c_char.from_buffer(m));assert libc.mprotect(base,len(raw),5)==0
off=int((R/'pair-server.map').read_text().split()[0],16);pair=C.CFUNCTYPE(None,C.c_void_p,C.c_void_p)(base+off)
page=mmap.PAGESIZE;assert page>=4096
def guarded():
 m=mmap.mmap(-1,page*3,prot=3);base=C.addressof(C.c_char.from_buffer(m));assert libc.mprotect(base,page,0)==libc.mprotect(base+2*page,page,0)==0
 return m,base+2*page
a,ae=guarded();b,be=guarded()
rng=random.Random(22082)
def state(end,n,seed):
 d=rng.randbytes(n);C.memmove(end-n,d,n);s=C.create_string_buffer(128);struct.pack_into('<Q',s,48,seed);struct.pack_into('<QQ',s,96,end-n,n)
 return s,oracle(seed,d)
cases=[(0,0),(0,4096),(4096,0),(1,1),(4096,4096),(4096,1),(1,4096),(4095,4096),(4096,4095)]
cases += [(rng.randrange(4097),rng.randrange(4097)) for _ in range(100)]
for n,k in cases:
 s,h=state(ae,n,rng.getrandbits(64));t,g=state(be,k,rng.getrandbits(64));pair(s,t)
 assert struct.unpack_from('<Q',s,48)[0]==h and struct.unpack_from('<Q',t,48)[0]==g
 assert struct.unpack_from('<Q',s,104)[0]==struct.unpack_from('<Q',t,104)[0]==0
for n in (0,1,7,4095,4096):
 s,h=state(ae,n,rng.getrandbits(64));pair(s,None);assert struct.unpack_from('<Q',s,48)[0]==h and struct.unpack_from('<Q',s,104)[0]==0
print(f'{len(cases)} two-lane guarded independent-seed cases and 5 scalar-tail cases passed')
