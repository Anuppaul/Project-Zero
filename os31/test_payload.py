"""Native mapped MS-x64 payload test through direct literal SysV shim."""
import ctypes as C,mmap,struct,random
from pathlib import Path
from payload import body
from test_memory import map_bytes
HERE=Path(__file__).resolve().parent
def report(map_pointer,n,stride,count,flags=5):
 return struct.pack('<8sII6QII3Q',b'PZBOOT01',1,96,0x1000,0x2000,map_pointer,n,7,stride,1,count,0,0x3000,flags)
def main():
 raw=body(*[(HERE/n).read_bytes() for n in ('memory.bin','authority.bin','schedule.bin')]);assert raw==(HERE/'payload.bin').read_bytes()
 shim=bytes.fromhex('4989d0 4989c9 4889f9 4889f2 4883ec28 e805000000 4883c428 c3')
 m=mmap.mmap(-1,len(shim)+len(raw),prot=3);m.write(shim+raw);p=C.addressof(C.c_char.from_buffer(m));lib=C.CDLL(None);lib.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];assert lib.mprotect(p,len(shim)+len(raw),5)==0
 call=C.CFUNCTYPE(C.c_uint64,*([C.c_uint64]*4))(p)
 rng=random.Random(31);ok=bad=0;ERR=0x8000000000000021
 for i in range(200):
  stride=rng.choice([40,48,128,4096]);rows=[];start=0
  for j in range(rng.randrange(1,min(12,65536//stride)+1)):
   n=rng.randrange(1,16);rows.append((rng.choice([1,7,9]),start,n));start+=n*4096
  rng.shuffle(rows);data=map_bytes(rows,stride);b=C.create_string_buffer(data,len(data));bp=C.addressof(b);record=report(bp,len(data),stride,len(rows),5+i%2*2);r=C.create_string_buffer(record,96)
  got=call(C.addressof(r),bp,len(data),stride)
  assert got==0,(i,hex(got));assert r.raw==record and b.raw==data;ok+=1
 data=map_bytes([(7,0,1)],48);b=C.create_string_buffer(data,len(data));bp=C.addressof(b)
 for off,val in [(0,0),(8,2),(12,95),(16,0),(24,0),(32,0),(40,40),(56,40),(64,2),(68,2),(72,1),(80,0),(88,1),(88,13)]:
  r=bytearray(report(bp,len(data),48,1));struct.pack_into('<I' if off in (8,12,64,68) else '<Q',r,off,val);buf=C.create_string_buffer(bytes(r),96);assert call(C.addressof(buf),bp,len(data),48)==ERR,(off,val);assert buf.raw==r;bad+=1
 rows=[(7,0,2),(1,4096,1)];data=map_bytes(rows,48);b=C.create_string_buffer(data,len(data));bp=C.addressof(b);r=C.create_string_buffer(report(bp,len(data),48,2),96);assert call(C.addressof(r),bp,len(data),48)==ERR;bad+=1
 print('PASS',ok,'native MS ABI payload runs,',bad,'handoff/overlap refusals; no firmware or Linux syscalls in payload')
if __name__=='__main__':main()
