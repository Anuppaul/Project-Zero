"""Scalar coordinate and color oracles for native control composition."""
import ctypes as C, mmap, random, struct, subprocess, sys
from pathlib import Path
D=Path(sys.argv[1])
P=C.c_void_p;U=C.c_uint32;Q=C.c_uint64
maps=[]
def load(i,*args):
    b=(D/f'{i}.bin').read_bytes()
    m=mmap.mmap(-1,len(b),prot=3);m.write(b);maps.append(m)
    p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0
    return C.CFUNCTYPE(C.c_int64,*args)(p)
scale=load(217,C.c_int32,U,U)
recolor=load(218,P,Q,P,Q)
r=random.Random(30217)
for i in range(50000):
    w=r.randrange(1,65536);design=r.randrange(1,1025)
    x=r.choice([-2**31,2**31-1,-1,0,w-1,w,r.randrange(-100,w+100)])
    assert scale(x,w,design)==max(0,min(design,x*design//w))
for w,h in [(0,1),(65536,1),(1,0),(1,1025),(2**32-1,1)]:
    assert scale(0,w,h)==-22
roles={0xfffaf7:1,0xd0d8e2:6,0xa075ad:4,0xdae8f3:6,0xe0a0b8:5,
       0x986288:4,0xc8c8c8:2,0xa8a8a8:7,0xb877aa:4,0xeeeeee:6,0xffffff:1}
def array(v):return (U*len(v))(*v)
total=0
for i in range(502):
    n=[1,1048576][i] if i<2 else r.randrange(8,2049)
    palette=[r.choice(list(roles)) if i%2 else r.randrange(1<<24) for _ in range(8)]
    src=r.choices([*roles,0x1234,0x80000000],k=n)
    overlap=n>=8 and i%3==0
    if overlap:src[:8]=palette
    data=array([44,*src,55]);ptr=C.byref(data,4)
    assert recolor(ptr,n,ptr if overlap else array(palette),8)==n
    assert list(data)==[44]+[palette[roles[c]] if c in roles else c for c in src]+[55]
    total+=n
data=array(list(roles));pal=array(range(8))
for i in range(8):
    pal[i]=1<<24
    assert recolor(data,len(data),pal,8)==-22 and list(data)==list(roles)
    pal[i]=0
for args in [(data,0,pal,8),(data,1048577,pal,8),(None,1,pal,8),(data,1,None,8),(data,1,pal,7),(data,1,pal,9),(data,2**64-1,pal,8)]:
    assert recolor(*args)==-22 and list(data)==list(roles)
print('50000 coordinate cases, 502 palette frames,',total,'pixels, 20 invalid calls passed')
