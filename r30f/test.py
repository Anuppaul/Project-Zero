"""Independent responsive geometry, directional focus and state oracles."""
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
layout=load(222,U,U,U,P);move=load(223,U,U,U);state=load(224,U,U,U)
r=random.Random(30222)
for w in range(240,769):
    c=1 if w<400 else 2 if w<704 else 4
    for h in [320,768,r.randrange(320,769)]:
        for i in range(4):
            dst=(U*4)()
            sx=(w-24)//c;sy=(h-72)//(4//c)
            assert layout(w,h,i,dst)==c and list(dst)==[18+i%c*sx,78+i//c*sy,sx-12,sy-12],(w,h,i,list(dst))
for c in (1,2,4):
    for i in range(4):
        for d,k in enumerate([-1,1,-c,c]):
            t=i+k
            assert move(i,c,d)==(t if 0<=t<4 and (d>=2 or t//c==i//c) else i)
for m in range(16):
    for f in range(4):
        for i in range(4):
            assert state(m,f,i)==sum(1<<b for b in [8,11,24,25,30,41])+16*((m>>i)&1)+4096*(f==i)
for args in [(239,320,0),(769,320,0),(400,319,0),(400,769,0),(400,400,4)]:
    assert layout(*args,dst)==-22
assert layout(400,400,0,None)==-22
for fn,args in [(move,(4,1,0)),(move,(0,3,0)),(move,(0,2,4)),(state,(16,0,0)),(state,(0,4,0)),(state,(0,0,4))]:
    assert fn(*args)==-22
print('6348 rectangles, 48 directional transitions, 256 states and 12 invalid calls passed')
