"""Independent navigation state and geometry oracles."""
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
grid=load(219,P,U,U,U)
choice=load(220,P,U,U)
hit=load(221,U,U,U,U,U,U)
rng=random.Random(30219);r=rng.randrange
def check(fn,src,args,expected,ret):
    buf=(U*(len(src)+2))(77,*src,88)
    got=fn(C.byref(buf,4),*args)
    assert got==ret and list(buf)==[77,*expected,88],(src,args,expected,ret,got,list(buf))
for _ in range(30000):
    n=r(1,65537);v=r(1,n+1);cols=r(1,257);top=r(n-v+1);i=top+r(v);c=r(cols)
    src=[n,v,cols,i,c,top];op=r(12);a=b=0
    if op==9:a=r(v);b=r(cols);i=top+a;c=b
    if op in (1,2,5,6,7,8):i=min(n-1,max(0,i+{1:-1,2:1,5:-i,6:n,7:-v,8:v}[op]))
    if op in (3,4):c=min(cols-1,max(0,c+(-1 if op==3 else 1)))
    if op>=10:
        top=min(n-v,max(0,top+(-1 if op==10 else 1)));i=min(top+v-1,max(top,i))
    top=max(i-v+1,min(top,i))
    check(grid,src,[op,a,b],[n,v,cols,i,c,top],i)
    n=r(1,257);committed=r(n);opened=r(2);cursor=r(n) if opened else committed
    src=[n,committed,opened,cursor];op=r(2,7) if opened else rng.choice([1,6]);a=ret=0
    if op==1:opened=1
    if op in (2,3):cursor=(cursor+(1 if op==3 else -1))%n
    if op==5:opened=0;cursor=committed
    if op in (4,6):
        if op==6:a=cursor=r(n)
        opened=0;committed=cursor;ret=cursor+1
    check(choice,src,[op,a],[n,committed,opened,cursor],ret)
    w,h,m,n=[r(1,65536) for _ in range(4)]
    x,y=r(200),r(200);u=r(-5,m+4);v=r(-5,n+4)
    a=max(0,x+u*w);b=max(0,y+v*h)
    expected=((b-y)//h<<16)|((a-x)//w) if x<=a<x+w*m and y<=b<y+h*n else -1
    assert hit(a,b,x,y,w+h*65536,m+n*65536)==expected
for fn,src,args,bad,events in [
    (grid,[12,6,2,4,1,2],[0,0,0],[0,0,257,8,2,7],[(12,0,0),(0,1,0),(9,6,0),(9,0,2)]),
    (choice,[3,1,0,1],[1,0],[0,3,2,2],[(0,0),(4,0),(6,3),(1,1)])]:
    assert fn(None,*args)==-22
    for i,val in enumerate(bad):
        d=src.copy();d[i]=val;check(fn,d,args,d,-22)
    for e in events:check(fn,src,e,src,-22)
for w,h in [(0,1),(1,0),(65536,65537),(65537,65536),(1,65537),(65537,1)]:
    assert hit(0,0,0,0,w,h)==-22
print('90000 seeded cases and 26 refusals passed')
