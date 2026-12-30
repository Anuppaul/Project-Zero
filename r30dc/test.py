"""Independent focus, theme, key and differential UTF-8 label tests."""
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
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from r30db.build import table
from r30dc.window import LABELS
b={i:C.create_string_buffer(data) for i,_,data,_,_ in table()}
def old(i,*args):
    m=mmap.mmap(-1,len(b[i]),prot=3);m.write(b[i].raw);maps.append(m)
    p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(m)),5)==0
    return C.CFUNCTYPE(C.c_int64,*args)(p)
focus=load(213,U,U,U)
theme=load(214,P,U,P,Q)
label=load(215,P,Q,P,P,Q,P)
key=load(216,U,U,U)
doc=old(181,P,Q,P,Q,P,Q)
raster=old(182,P,Q,P,Q,P,Q)
mapper=old(185,U,U)
r=random.Random(213216)
for i in range(20000):
    mask=r.getrandbits(32);idx=r.randrange(32);back=r.randrange(2)
    enabled=[x for x in range(32) if (mask>>x)&1]
    expected=enabled[(enabled.index(idx)+(-1 if back else 1))%len(enabled)] if idx in enabled else -22
    assert focus(mask,idx,back)==expected
for i in range(32):
    assert focus(1<<i,i,0)==focus(1<<i,i,1)==i
assert focus(0,0,0)==focus(1,32,0)==focus(1,0,2)==-22
for i in range(1000):
    a=(U*16)(*[r.randrange(1<<24) for _ in range(16)])
    k=i%2;expected=list(a)[8*k:8*k+8]
    assert theme(a,k,C.byref(a,16),8)==8 and list(a)[4:12]==expected
a=(U*16)();out=(U*8)(*range(8))
for i in range(16):
    a[i]=0x1000000
    assert theme(a,i//8,out,8)==-22 and list(out)==list(range(8))
    a[i]=0
for args in [(None,0,out,8),(a,0,None,8),(a,2,out,8),(a,0,out,7),(a,0,out,9)]:
    assert theme(*args)==-22
cases=0
for sym in list(range(32,127))+list(range(0x1000980,0x1000a00))+[0xff09,0xfe20,0xff0d,0xff8d,0xff08,0xff51,0xff53]:
    for mods in range(8):
        for role in (0,1):
            if sym==0xff09:expected=-2 if mods&1 else -1
            elif sym==0xfe20:expected=-2
            elif role:expected=-3 if sym in (32,0xff0d,0xff8d) else 0
            else:expected=mapper(sym,mods)
            assert key(sym,mods,role)==expected
            cases+=1
assert key(32,0,2)==-22
ctx=struct.pack('<4Q',C.addressof(b[177]),387272,C.addressof(b[133]),15656)
n=640*384
glyph=C.create_string_buffer(768*24)
lines=[line for x,y,k,line in LABELS]+['কি','বাংলা','Aকি','ক্ষ','AV']+[''.join(r.choices(['A','v','b','কি','ক','a','1'],k=10)) for _ in range(91)]
for line in lines:
    raw=line.encode()
    cmd=struct.pack('<6I3Q',640,384,20,54,r.randrange(1<<24),256,C.addressof(b[178]),427212,0)
    src=(U*n)();dst=(U*n)()
    count=doc(raw,len(raw),ctx,32,glyph,768)
    assert count>0,(line,count)
    expected=raster(src,n,cmd,48,glyph,count)
    assert expected>0 and label(dst,n,cmd,raw,len(raw),ctx)==expected and bytes(src)==bytes(dst),line
assert label(dst,n,cmd,b'a'*256,256,ctx)==-28
for raw in (b'',b'\xff',b'\n',b'a'*257,b'\xe0\xa4'):
    dst=(U*n)()
    assert label(dst,n,cmd,raw,len(raw),ctx)<0 and bytes(dst)==bytes(n*4)
print('20000 focus, 32 singleton, 1000 overlapping themes,',cases,'key routes,',len(lines),'label frames and invalid inputs passed')
