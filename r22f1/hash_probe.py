"""Literal standalone FNV fixtures; not compiler output. SysV (h, p, n)."""
import pathlib,sys,ctypes as C,mmap,random,time,statistics,csv
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22d2'))
from fixtures import Image
P=1099511628211;MASK=(1<<64)-1
VARIANTS=('loop','unroll8','al8','al16')
def build(mode):
 a=Image();h,L,j=a.h,a.label,a.rel
 # rax=h, rsi=data, rcx=count, r8=P
 h('4889f8 4889d1 49b8b301000000010000 4885c9');j('0f84','end')
 if mode!='loop':
  width=16 if mode=='al16' else 8
  h('4883f9%02x'%width);j('0f82','tail')
  L('block')
  for i in range(width):
   if mode.startswith('al'):
    h('3206' if i==0 else '3246%02x'%i);h('490fafc0')
   else:
    h('0fb616' if i==0 else '0fb656%02x'%i);h('4831d0 490fafc0')
  h('4883c6%02x 4883e9%02x 4883f9%02x'%(width,width,width));j('0f83','block')
  h('4885c9');j('0f84','end')
 L('tail')
 h('0fb616 4831d0 490fafc0 48ffc6 48ffc9');j('0f85','tail')
 L('end');h('c3')
 return a.finish()
def bind(d):
 m=mmap.mmap(-1,len(d),prot=3);m.write(d);p=C.addressof(C.c_char.from_buffer(m));libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];assert libc.mprotect(p,len(d),5)==0
 return m,C.CFUNCTYPE(C.c_uint64,C.c_uint64,C.c_void_p,C.c_size_t)(p)
def oracle(h,d):
 for b in d:h=((h^b)*P)&MASK
 return h
def run(out):
 import os
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 rng=random.Random(2208);d=rng.randbytes(1048576);buf=C.create_string_buffer(d);h0=14695981039346656037
 fs={}
 for b in VARIANTS:
  raw=build(b);(out/f'hash-{b}.bin').write_bytes(raw);fs[b]=bind(raw)
 for n in list(range(65))+[4095,4096,4097,1048576]:
  h=rng.getrandbits(64);want=oracle(h,d[:n])
  for b,(m,f) in fs.items():assert f(h,buf,n)==want,(b,n)
 rows=[]
 for r in (1,2):
  for g in range(15):
   order=[VARIANTS[(g+i)%len(VARIANTS)] for i in range(len(VARIANTS))]
   if (g//4+r)%2:order.reverse()
   for b in order:
    f=fs[b][1];start=time.process_time_ns()
    for _ in range(16):v=f(h0,buf,len(d))
    ns=time.process_time_ns()-start
    assert v==oracle_digest
    rows.append((r,g,b,16*len(d),ns))
 with open(out/'hash-profile.csv','w') as f:w=csv.writer(f);w.writerow(('repeat','group','variant','bytes','cpu_ns'));w.writerows(rows)
 for r in (1,2):
  for b in VARIANTS:print(r,b,statistics.median(x[-1]/x[-2] for x in rows if x[0]==r and x[2]==b))
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]);oracle_digest=oracle(14695981039346656037,random.Random(2208).randbytes(1048576));run(out)
