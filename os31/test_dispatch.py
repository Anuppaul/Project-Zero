"""Actual native mediated dispatch versus independent request/queue oracle."""
from pathlib import Path
import ctypes as C,struct,mmap,random
from dispatch import body
ROOT=Path(__file__).resolve().parent
Q=C.c_uint64
def table(gen=9,grants=((1,1,8),(2,1,1),(3,1,9))):
 return struct.pack('<8sIIQQ',b'PZAUTH01',1,len(grants),gen,0)+b''.join(struct.pack('<QQIIQ',s,r,rights,0,0) for s,r,rights in grants)
def queue(records,seq):
 return struct.pack('<8sIIQQ',b'PZOSQ001',32,len(records),seq,0)+b''.join(struct.pack('<QQIIQ',*r) for r in records)+bytes((32-len(records))*32)
def main():
 raw,labels=body((ROOT/'authority.bin').read_bytes(),(ROOT/'schedule.bin').read_bytes())
 assert raw==(ROOT/'dispatch.bin').read_bytes();m=mmap.mmap(-1,len(raw),prot=3);m.write(raw)
 addr=C.addressof(C.c_char.from_buffer(m));lib=C.CDLL(None);lib.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];assert lib.mprotect(addr,len(raw),5)==0
 f=C.CFUNCTYPE(C.c_int64,*([Q]*6));call=f(addr);sched=f(addr+labels['scheduler'])
 rng=random.Random(3102);grant=table();auth=C.create_string_buffer(grant,len(grant))
 work=C.create_string_buffer(1056);out=C.create_string_buffer(32);records=[];seq=1;C.memmove(work,queue(records,seq),1056)
 a=C.addressof(auth);q=C.addressof(work);o=C.addressof(out)
 allow=deny=stale=malformed=other=take=0
 for step in range(5000):
  if step%7==0:
   tick=rng.randrange(8);ready=[r for r in records if r[1]<=tick]
   prior=work.raw;out.raw=b'O'*32
   result=sched(q,1056,2,tick,0,o)
   if ready:
    r=min(ready,key=lambda x:(x[2],x[1],x[4]));assert result==0 and out.raw==struct.pack('<QQIIQ',*r);records.remove(r);take+=1
   else:assert result==-2 and work.raw==prior and out.raw==b'O'*32
   assert work.raw==queue(records,seq);continue
  subject=rng.randrange(1,6);gen=rng.choice([9,9,9,8]);resource=rng.choice([1,1,1,2]);ident=rng.randrange(1,100);tick=rng.randrange(8);prio=rng.randrange(9)
  req=struct.pack('<5QII',subject,resource,gen,ident,tick,prio,0);b=C.create_string_buffer(req,len(req));prior=work.raw
  if resource!=1:expect=-22;malformed+=1
  elif gen!=9:expect=-116;stale+=1
  elif subject not in (1,3):expect=-13;deny+=1
  elif prio>7:expect=-22;malformed+=1
  elif any(r[0]==ident for r in records):expect=-17;other+=1
  elif len(records)==32:expect=-28;other+=1
  else:expect=0;records.append((ident,tick,prio,0,seq));seq+=1;allow+=1
  got=call(a,len(grant),q,1056,C.addressof(b),48);assert got==expect,(step,got,expect,req)
  assert work.raw==queue(records,seq) and auth.raw==grant and b.raw==req
  if expect:assert work.raw==prior
 b=C.create_string_buffer(struct.pack('<5QII',1,1,9,5,0,0,0),48);p=C.addressof(b);old=work.raw
 for args in [(a,len(grant),q,1055,p,48),(a,len(grant),q,1056,p,47),(a,len(grant),q,1056,q,48),(q,32,q,1056,p,48),(a,len(grant),q,1056,a,48),(0,len(grant),q,1056,p,48)]:
  assert call(*args)==-22 and work.raw==old
 print('PASS 5000 mediated native operations; allowed',allow,'denied',deny,'stale',stale,'malformed',malformed,'duplicate/full',other,'ready takes',take,'plus six alias/extent refusals')
if __name__=='__main__':main()
