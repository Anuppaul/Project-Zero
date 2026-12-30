"""External native memory admission differential and guarded tests."""
import ctypes as C,mmap,struct,random,time,statistics
from pathlib import Path
from memory import body
from hashlib import sha256
Q=C.c_uint64
def map_bytes(rows,stride):
 return b''.join(struct.pack('<IIQQQQ',t,0,base,0,pages,0)+b'\xA7'*(stride-40) for t,base,pages in rows)
def oracle(rows):
 conv=[(base,n) for t,base,n in rows if t==7]
 return struct.pack('<8sII6Q',b'PZMEM001',1,len(rows),sum(n for _,_,n in rows),sum(n for _,n in conv),max(base+n*4096 for _,base,n in rows),min((b for b,_ in conv),default=(1<<64)-1),len(conv),0)
def main():
 raw=Path(__file__).with_name('memory.bin').read_bytes();assert raw==body()
 m=mmap.mmap(-1,len(raw),prot=3);m.write(raw);addr=C.addressof(C.c_char.from_buffer(m));libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];assert libc.mprotect(addr,len(raw),5)==0;fn=C.CFUNCTYPE(C.c_int64,*([Q]*6))(addr)
 def call(inp,length,stride,out,extent=64,version=1):return fn(inp,length,stride,out,extent,version)
 rng=random.Random(3101);ok=bad=0
 def check(rows,stride=48):
  nonlocal ok
  a=map_bytes(rows,stride);src=C.create_string_buffer(a,len(a));out=C.create_string_buffer(b'G'*96,96);old=src.raw
  assert call(C.addressof(src),len(a),stride,C.addressof(out)+16)==0
  assert out.raw==b'G'*16+oracle(rows)+b'G'*16 and src.raw==old
  ok+=1
 def refuse(rows,stride=48,**kw):
  nonlocal bad
  a=map_bytes(rows,stride);src=C.create_string_buffer(a or b'X');out=C.create_string_buffer(b'X'*64,64);snap=src.raw
  p=C.addressof(src);d=C.addressof(out)
  assert call(kw.get('p',p),kw.get('n',len(a)),kw.get('s',stride),kw.get('d',d),kw.get('e',64),kw.get('v',1))==-22
  assert out.raw==b'X'*64 and src.raw==snap;bad+=1
 for i in range(600):
  rows=[];base=4096*rng.randrange(0,1024)
  for j in range(rng.randrange(1,80)):
   pages=rng.randrange(1,4096);rows.append((rng.choice([0,1,2,3,4,5,6,7,7,7,9,11,12,14,0x80000001]),base,pages));base+=(pages+rng.randrange(3))*4096
  rng.shuffle(rows);check(rows,rng.choice([40,48,56,64,128,256]))
 check([(7,0,1)]);check([(1,0,1)]);check([(i%15,i*8192,1) for i in range(1638)],40)
 for rows in [[(7,1,2)],[(7,0,0)],[(7,0,1<<52)],[(7,(1<<64)-4096,1)],[(7,0,2),(1,4096,1)],[(1,4096,1),(7,0,2)],[]]:refuse(rows)
 for kw in [dict(n=0),dict(n=47),dict(n=65537),dict(s=0),dict(s=39),dict(s=41),dict(s=4104),dict(p=0),dict(d=0),dict(e=63),dict(v=2),dict(p=(1<<64)-16),dict(d=(1<<64)-16)]:refuse([(7,0,1)],**kw)
 src=C.create_string_buffer(map_bytes([(7,0,2),(1,8192,1)],48),96);snap=src.raw
 assert call(C.addressof(src),96,48,C.addressof(src)+8)==-22 and src.raw==snap;bad+=1
 libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];pg=mmap.PAGESIZE
 with mmap.mmap(-1,pg*6,prot=3) as arena:
  base=C.addressof(C.c_char.from_buffer(arena));s=base+2*pg-48;d=base+5*pg-64
  C.memmove(s,map_bytes([(7,0x2000,9)],48),48)
  for i in (0,2,3,5):assert libc.mprotect(base+i*pg,pg,0)==0
  assert libc.mprotect(base+pg,pg,1)==0
  assert call(s,48,48,d)==0 and C.string_at(d,64)==oracle([(7,0x2000,9)])
  for i in range(6):assert libc.mprotect(base+i*pg,pg,3)==0
 print('PASS',ok,'independent exact memory summaries,',bad,'atomic refusal cases, exact guard-page and read-only source')
 rows=[(7 if i%3 else 1,i*4096*10,10) for i in range(64)];b=map_bytes(rows,48);s=C.create_string_buffer(b);d=C.create_string_buffer(64);p=C.addressof(s);q=C.addressof(d);times=[]
 for _ in range(9):
  t=time.perf_counter_ns()
  for i in range(2000):assert call(p,len(b),48,q)==0
  times.append((time.perf_counter_ns()-t)/2000)
 print('BENCH 64 descriptors, 18000 native calls via ctypes; median',round(statistics.median(times)),'ns/call; sha256',sha256(raw).hexdigest())
if __name__=='__main__':main()
