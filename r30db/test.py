"""Independent scalar geometry, event and ELF oracle."""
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
choose=load(211,U,U,U,U,U)
paint=load(212,P,Q,P,Q)
def event(n,i,w,k,x):
    return [i,x*n//w,max(0,i-1),min(n-1,i+1),0,n-1][k]
def frame(d,b):
    w,h,n,m,mode,s,fg,accent,*v=d
    groups=[x*n//w for x in range(w)]
    ys=[h-1-(h-1)*y//m for y in v]
    if not mode:
        for x,i in enumerate(groups):
            for p in range(ys[i]*w+x,w*h,w):
                b[p]=accent if s==i else fg
    else:
        pts=[(groups.index(i),y) for i,y in enumerate(ys)]
        for i,(x,y) in enumerate(pts):
            u,z=pts[max(0,i-1)]
            steps=max(abs(x-u),abs(y-z),1)
            for j in range(steps+1):
                b[(z+int((y-z)*j/steps))*w+u+int((x-u)*j/steps)]=accent if i==s else fg
        x,y=pts[s];b[y*w+x]=accent
    return b
def array(d):return (U*len(d))(*d)
rng=random.Random(211212)
r=rng.randrange
for t in range(60000):
    w=r(1,1025);n=r(1,min(256,w)+1);i=r(n);k=r(6);x=r(w) if k==1 else 0
    assert choose(n,i,w,k,x)==event(n,i,w,k,x)
for args in [(0,0,1,0,0),(257,0,257,0,0),(2,2,2,0,0),(1,0,1025,0,0),(3,1,2,0,0),(2,0,2,6,0),(2,1,2,1,2),(2,1,2,2,1)]:
    assert choose(*args)==-22
pixels=0
for t in range(1000):
    w,h,n=[(1,1,1),(1024,1024,256),(257,1,256),(1,1024,1)][t//2] if t<8 else (r(1,130),r(1,90),0)
    n=n or r(1,w+1);m=rng.choice([1,100,2**32-1])
    d=[w,h,n,m,t%2,r(n),r(1<<24),r(1<<24)]+[r(m+1) for _ in range(n)]
    b=[0x12345678]*(w*h);buf=array([123]+b+[456])
    assert paint(C.byref(buf,4),len(b),array(d),len(d))==len(b)
    expected=[123]+frame(d,b)+[456]
    assert list(buf)==expected,(t,next((i,x,y) for i,(x,y) in enumerate(zip(buf,expected)) if x!=y))
    pixels+=len(b)
d=[16,8,3,100,1,1,20,30,45,22,100]
for k,v in enumerate([0,1025,2,0,2,3,1<<24,1<<24,101,101,101]):
    f=d.copy();f[k]=v;b=array([17]*128)
    assert paint(b,128,array(f),len(f))==-22 and list(b)==[17]*128
b=array([17]*128)
for args in [(None,128,array(d),11),(b,128,None,11),(b,127,array(d),11),(b,128,array(d),8),(b,128,array(d),265),(b,128,array(d),10),(b,128,array(d),2**64-1)]:
    assert paint(*args)==-22 and list(b)==[17]*128
for mode in [0,1]:
    d[4]=mode;b=array(d+[0]*117)
    assert paint(b,128,b,11)==128 and list(b)==frame(d,d+[0]*117)
def run(b):
    p=subprocess.run([D/'chart-demo'],input=b,capture_output=True,timeout=3)
    return p.returncode,p.stdout,p.stderr
for mode in [0,1]:
    for op in range(6):
        for x in (range(128) if op==1 else [0]):
            s=event(8,3,128,op,x)
            expected=frame([128,64,8,100,mode,s,0x206f75,0xbd512a,12,42,28,75,61,100,25,55],[0xfff6ed]*8192)
            assert run(struct.pack('<3I',mode,op,x))==(0,bytes(array(expected)),b'')
for b in [b'',bytes(11),bytes(13),bytes(200),struct.pack('<3I',2,0,0),struct.pack('<3I',1,1,128),struct.pack('<3I',0,6,0)]:
    assert run(b)==(1,b'',b'')
print('60000 events, 1000 frames,',pixels,'pixels, 26 invalid calls, 2 aliases, 266 CLI frames, 7 CLI refusals passed')
