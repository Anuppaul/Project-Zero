"""External ICU/HarfBuzz independent navigation and viewport oracle."""
import ctypes as C,struct,random,sys,time,statistics,mmap
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'r30t'),str(ROOT/'r30s')]
from test_display import state,expect
from test_text import setup,native,Mixed,P,Q
from test_wrap import oracle as layout_oracle
from geometry import body
from ctypes.util import find_library

entries,shape,_,doc,_=setup(ROOT/'r30s/expanded.pzc')
gr=native(entries[135]);props=C.create_string_buffer(entries[133]);geom=native(body());mixed=Mixed()
def make(s,c,a,width,p='',pc=0):
 st=state(s,c,a,p,pc)
 return st,layout_oracle(expect(mixed,st),width)
# External ICU character boundaries over UTF-16, translated to UTF-8 bytes.
icu=C.CDLL(find_library('icui18n'));version=find_library('icui18n').split('.')[-1]
def ic(name,restype,argtypes):
 f=getattr(icu,name+'_'+version);f.restype=restype;f.argtypes=argtypes;return f
open_br=ic('ubrk_open',P,[C.c_int,C.c_char_p,P,C.c_int32,C.POINTER(C.c_int32)])
next_br=ic('ubrk_next',C.c_int32,[P]);first_br=ic('ubrk_first',C.c_int32,[P]);close_br=ic('ubrk_close',None,[P])
def breaks(s):
 raw=s.encode('utf-16-le');u=C.create_string_buffer(raw)
 err=C.c_int32(0);it=open_br(0,b'en_US',C.addressof(u),len(raw)//2,C.byref(err));assert it and err.value<=0
 try:
  out=[];k=first_br(it)
  while k>=0:
   out.append(len(raw[:k*2].decode('utf-16-le').encode()));k=next_br(it)
  return out
 finally:close_br(it)
U=0xffffffff
def invoke(layout,st,op,c,a,extend,desired,scroll,visible,x,y,aff):
 source=C.create_string_buffer(st,len(st))
 req=struct.pack('<12I4Q',op,c,a,extend,desired&U,scroll,visible,x&U,y&U,struct.unpack_from('<I',layout)[0],aff&U,0,C.addressof(source),C.cast(gr,P).value,C.addressof(props),len(entries[133]))
 dest=C.create_string_buffer(b'Q'*64,64)
 rc=geom(layout,len(layout),req,80,C.byref(dest,16),32)
 assert source.raw==st and dest.raw[:16]==b'Q'*16 and dest.raw[48:]==b'Q'*16
 return rc,struct.unpack('<8I',dest.raw[16:48]),dest.raw[16:48]
def row_oracle(layout,s):
 h=struct.unpack_from('<8I',layout);n,g,l,*_=h
 lines=list(struct.iter_unpack('<8I',layout[32:32+32*l]));groups=list(struct.iter_unpack('<8I',layout[32+32*l:]))
 rows=[];stops=breaks(s)
 for j,line in enumerate(lines):
  f,k,_,_,lo,hi,w,kind=line
  for b in stops:
   if b<lo or b>hi or (b==hi and kind==2):continue
   xx=w if b==hi else next(x0+(x1-x0)*(b-l0)//(h0-l0) for _,_,l0,h0,_,x0,x1,_ in groups[f:f+k] if l0<=b<h0)
   rows.append((b,xx,j))
 return rows,l
def reference(rows,l,op,c,a,extend,desired,scroll,vis,x,y,aff):
 desired=U if desired<0 else desired
 ix=[i for i,(b,_,_) in enumerate(rows) if b==c]
 i=next((i for i in ix if rows[i][2]==aff),ix[-1]);v=rows[i]
 if op in (1,2):
  desired=U
  if not extend and c!=a:
   ix=[i for i,r in enumerate(rows) if r[0]==(min(c,a) if op==1 else max(c,a))]
   i=ix[0] if op==1 else ix[-1]
  else:i=max(0,min(i+(-1 if op==1 else 1),len(rows)-1))
 elif op in (3,4):
  if desired==U:desired=v[1]
  line=v[2]+(-1 if op==3 else 1)
  if 0<=line<l:i=min((j for j,r in enumerate(rows) if r[2]==line),key=lambda j:abs(rows[j][1]-desired))
 elif op==5:
  line=max(0,min(scroll+y,l-1));i=min((j for j,r in enumerate(rows) if r[2]==line),key=lambda j:abs(rows[j][1]-x));desired=U
 c,cx,cy=rows[i];a=a if op in (0,6) or extend else c
 scroll=min(scroll,max(0,l-vis))
 if op!=6:scroll=min(scroll,cy) if cy<scroll else max(scroll,cy-vis+1)
 return c,a,desired,scroll,cx,cy,(cy-scroll)&U,cy

def main():
 rng=random.Random(296)
 corpus=['','A','ABC','A\nB','\nA','A\n','\n\n','A V AV VV','অ্যাপ','বাংলা ভাষা','কর্ম সূর্য','AV বাংলা\nকিংবা language','é A বি ','A'*1024,'\n'*1024]
 words=['A','V','Hello','é','বাংলা','অ্যাপ','কিংবা','কর্ম','সূর্য','র্ক্যী','দৌড়','হ্যাঁ','\n']
 corpus += [' '.join(rng.choices(words,k=rng.randrange(1,16))) for _ in range(180)]
 n=0;layoutcount=0;refused=0;times=[]
 for s in corpus:
  boundaries=breaks(s)
  st,layout=make(s,0,0,rng.choice([60,80,100,160,1024]))
  if layout is None:continue
  rows,l=row_oracle(layout,s)
  layoutcount+=1
  for j in range(70):
   c,a=rng.choice(boundaries),rng.choice(boundaries);op=rng.randrange(7);extend=rng.randrange(2)
   desired=rng.choice([-1,0,50,100,300]);scroll=rng.randrange(0,20);vis=rng.randrange(1,8)
   x=rng.randrange(-100,300);y=rng.randrange(-10,20);aff=rng.choice([-1,0,1,2,3])
   args=op,c,a,extend,desired,scroll,vis,x,y,aff
   rc,got,raw=invoke(layout,st,*args);want=reference(rows,l,*args)
   assert rc==0 and got==want,(s[:70],args,rc,got,want)
   n+=1
 # Pending motion refused, reveal and scroll use ID295 projected caret.
 for p in ('বাংলা','A\nB','কি'):
  st,layout=make('AB',1,1,80,p,len(p.encode()));assert layout
  h=struct.unpack_from('<8I',layout);c=1+len(p.encode());a=c
  for op in (0,6):
   rc,got,_=invoke(layout,st,op,c,a,0,-1,3,1,0,0,-1)
   sc=min(3,h[2]-1) if op==6 else h[3]
   assert rc==0 and got==(c,a,U,sc,h[4],h[3],(h[3]-sc)&U,h[3])
   n+=1
  for op in range(1,6):
   rc,got,raw=invoke(layout,st,op,c,a,0,-1,0,1,0,0,-1)
   assert rc==-22 and raw==b'Q'*32;refused+=1
 st,layout=make('অ্যাপ A',0,0,80)
 for c in (1,2,3,4,5,7,8,9,10,11):
  rc,got,raw=invoke(layout,st,0,c,0,0,-1,0,1,0,0,-1)
  assert rc==-22 and raw==b'Q'*32;refused+=1
 print(f'PASS {n:,} native geometry decisions over {layoutcount} independent shaped layouts; {refused} pending/interior boundary transactional refusals')

 # ABI malformed and overlap refusals.
 st,layout=make('A বাংলা\nABC',0,0,100)
 source=C.create_string_buffer(st,len(st))
 req=struct.pack('<12I4Q',0,0,0,0,U,0,3,0,0,struct.unpack_from('<I',layout)[0],U,0,C.addressof(source),C.cast(gr,P).value,C.addressof(props),len(entries[133]))
 out=C.create_string_buffer(b'Q'*32,32);calls=0
 def bad(l=layout,n=None,r=req,size=80,dst=out,cap=32):
  nonlocal calls
  rc=geom(l,len(l) if n is None else n,r,size,dst,cap)
  assert rc==-22 and out.raw==b'Q'*32,rc;calls+=1
 for n in [0,32,len(layout)-1,len(layout)+1,2**64-1]:bad(n=n)
 for size in (0,79,81,2**64-1):bad(size=size)
 for cap in (0,31,33,2**64-1):bad(cap=cap)
 bad(l=None,n=len(layout));bad(r=None);bad(dst=None)
 for off,val in [(0,7),(4,2049),(8,2049),(12,2),(16,1025),(24,0),(24,2050),(36,0),(40,2049),(44,1),(48,0),(56,0),(64,0),(72,1)]:
  q=bytearray(req);struct.pack_into('<I',q,off,val)
  if off in (48,56,64):struct.pack_into('<Q',q,off,0)
  bad(r=bytes(q))
 for off,val in [(0,2049),(4,2049),(8,0),(12,2049),(16,65536),(20,2049),(24,65536),(28,1),(32,1),(36,65536),(40,1),(44,65536),(48,1),(52,65536),(56,2049),(60,3)]:
  q=bytearray(layout);struct.pack_into('<I',q,off,val);bad(l=bytes(q))
 buf=C.create_string_buffer(layout,len(layout));bad(l=buf,dst=buf);assert buf.raw==layout
 rb=C.create_string_buffer(req,80);bad(r=rb,dst=rb);assert rb.raw==req
 # Read-only exact source span with inaccessible neighbours and exact guard output.
 page=mmap.PAGESIZE;libc=C.CDLL(None)
 def guard(size):
  rounded=(size+page-1)//page*page
  mm=mmap.mmap(-1,rounded+2*page,prot=3)
  base=C.addressof(C.c_char.from_buffer(mm))
  assert libc.mprotect(P(base),Q(page),0)==0
  assert libc.mprotect(P(base+page+rounded),Q(page),0)==0
  return mm,base,rounded,base+page+rounded-size
 m,b,q,p=guard(len(layout));C.memmove(p,layout,len(layout))
 assert libc.mprotect(P(b+page),Q(q),1)==0
 mo,_,_,dst=guard(32)
 rc=geom(p,len(layout),req,80,dst,32)
 assert rc==0 and struct.unpack('<8I',C.string_at(dst,32))==(0,0,U,0,0,0,0,0)
 print(f'PASS {calls} malformed extent, structure, pointer and overlap refusals; exact guard/read-only spans')
 # Actual timing, repeated native call on pinned mixed sentence.
 st,layout=make(' '.join(['বাংলা language পরীক্ষা']*8),0,0,160)
 source=C.create_string_buffer(st,len(st));req=struct.pack('<12I4Q',4,0,0,0,U,0,4,0,0,struct.unpack_from('<I',layout)[0],U,0,C.addressof(source),C.cast(gr,P).value,C.addressof(props),len(entries[133]));out=C.create_string_buffer(32)
 for _ in range(9):
  start=time.perf_counter_ns()
  for i in range(1000):assert geom(layout,len(layout),req,80,out,32)==0
  times.append((time.perf_counter_ns()-start)/1000)
 print(f'BENCH 9000 calls median {statistics.median(times):.0f} ns/call, min {min(times):.0f} max {max(times):.0f}')
if __name__=='__main__':main()
