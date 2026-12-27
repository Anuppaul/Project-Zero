"""Independent exact envelope oracle, structural mutations and real supervisor exits."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,resource,importlib.util,hashlib,fcntl,signal,tempfile,time,json,itertools
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('supervised_oracle',ROOT/'r28az/test.py')
AZ=importlib.util.module_from_spec(spec);spec.loader.exec_module(AZ)
AY,AX,AW,AU,AV,AT,H,P,AI,AJ,AK,AN,AO,plan,produce,intent,publisher=AZ.AY,AZ.AX,AZ.AW,AZ.AU,AZ.AV,AZ.AT,AZ.H,AZ.P,AZ.AI,AZ.AJ,AZ.AK,AZ.AN,AZ.AO,AZ.plan,AZ.produce,AZ.intent,AZ.publisher
supervisor=ROOT/'r28az/fixtures/supervised-resync.elf'
def want(raw,st):
 inner=json.loads(raw[432:-32])
 return json.dumps(dict(inspection='supervised-resync-consistent',supervisor_wait_status=st,verifier_wait_status=struct.unpack_from('<I',raw,20)[0],supervised_body_sha256=raw[-32:].hex(),receipt=inner),separators=(',',':')).encode()+b'\n'
def inspect(exe,bfd,afd,ofd,args,st,raw,code=0,**kw):
 actual,out=AU.observed(exe,[*args,str(st)],bfd,afd,ofd,raw,**kw)
 assert actual==code<<8,(actual,code,args,raw[:96].hex(),out)
 assert out==(want(raw,int(st)) if code in (0,10) else b''),(out,want(raw,int(st)) if code in (0,10) else b'')
 return out
def actual(bfd,afd,ofd,args,code=0,status=0,phases=None,**kw):
 st,raw=AU.observed(supervisor,[*args,'10'],bfd,afd,ofd,**kw)
 assert st==code<<8,(st,code)
 assert raw==AZ.expected(bfd,afd,ofd,args,status,phases if phases is not None else AX.FULL if status in (0,10) else AX.ZERO)
 return st,raw
def outcome(exe,bfd,afd,ofd,n,tok,st,q,raw,code=0):
 ar=AW.args(n,tok,st,q,raw);seen,receipt=actual(bfd,afd,ofd,ar,10 if code else 0,code)
 return inspect(exe,bfd,afd,ofd,ar,seen,receipt,10 if code else 0)
def seal(b):return b+hashlib.sha256(b).digest()
def edit(raw,off,b):
 body=bytearray(raw[:-32]);body[off:off+len(b)]=b
 return seal(bytes(body))
def rebuild(raw,record=None,line=None,producer=None,verifier=None):
 head=bytearray(raw[:96]);r=raw[96:432] if record is None else record;l=raw[432:-32] if line is None else line
 struct.pack_into('<II',head,24,len(r),len(l))
 if producer is not None:struct.pack_into('<I',head,16,producer)
 if verifier is not None:struct.pack_into('<I',head,20,verifier)
 return seal(bytes(head)+r+l)
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);o=Path(t)/'events';o.mkdir(mode=0o700);ofd=os.open(o,os.O_RDONLY|os.O_DIRECTORY);n='bundle';q=o/'event'
  b=H.expected([(1,0,0)],'summary');AJ.place(d/n,b);AJ.place(a/n,AK.record(d,n,b))
  tok=intent(bfd,afd,d,a,n);hist,packet=produce(bfd,afd,n,tok);AU.publish(publisher,bfd,afd,ofd,n,tok,hist,packet)
  args=AW.args(n,tok,hist,q,packet);st,raw=actual(bfd,afd,ofd,args)
  def v(r=raw,s=st,ar=args,c=0,**kw):return inspect(exe,bfd,afd,ofd,ar,s,r,c,**kw)
  v();assert v()==v();ok('actual supervisor output independently verified with exact reconstructed JSON')
  for i in range(len(raw)):
   r=bytearray(raw);r[i]^=1;v(bytes(r),c=9)
  ok('every byte corruption of actual complete envelope refused')
  for i in range(len(raw)):v(raw[:i],c=9)
  for r in (raw+b'x',raw*2,b'x'*1489):v(r,c=9)
  ok('every truncation, trailing and oversized envelope refused')
  for off,val in ((0,b'BADMAGIC'),(8,struct.pack('<I',2)),(12,struct.pack('<I',95)),(16,struct.pack('<I',9)),(20,struct.pack('<I',2560)),(24,struct.pack('<I',335)),(28,struct.pack('<I',0)),(28,struct.pack('<I',1025)),(32,bytes([raw[32]^1])),(95,bytes([raw[95]^1]))):v(edit(raw,off,val),c=9)
  ok('rehashed invalid header, exact executable pins, lengths and raw waits refused')
  for off,val in ((0,b'BADMAGIC'),(8,struct.pack('<I',2)),(12,struct.pack('<I',335)),(40,struct.pack('<I',0)),(44,struct.pack('<I',65)),(176,b'/'),(240,b'.'),(182,b'x'),(245,b'x'),(64,raw[144:160]),(36,struct.pack('<I',65536)),(16,struct.pack('<I',14))):
   r=AY.edit(raw[96:432],off,val);v(rebuild(raw,record=r),c=9)
  for i in range(336):
   r=bytearray(raw[96:432]);r[i]^=1;v(rebuild(raw,record=bytes(r)),c=9)
  ok('all 336 embedded record corruptions with valid outer digest refused')
  line=raw[432:-32]
  for i in range(len(line)):
   l=bytearray(line);l[i]^=1;v(rebuild(raw,line=bytes(l)),c=9)
  for l in (line[:-1],line+b'\n',b' '+line,b'{}\n',b'x'*1024,b'x'*1025):v(rebuild(raw,line=l),c=9)
  ok('every inner JSON byte mutation and alternate framing with valid outer digest refused')
  for code in (0,3,7,8,9,10,13):
   ar=list(args);ar[2]='2560' if code==10 else '0'
   valid={AX.FULL} if code in (0,10) else {AX.ZERO,(1,1,0,0),(1,1,1,0),(1,2,1,1),(1,2,2,1)} if code==8 else {AX.ZERO}
   for ph in itertools.product(range(3),range(4),range(4),range(4)):
    r=AZ.expected(bfd,afd,ofd,ar,code,ph);v(r,2560 if code else 0,ar,(10 if code else 0) if ph in valid else 9)
  ok('1344 fully rehashed status-counter and canonical JSON combinations')
  for code in (0,8,10):
   ar=list(args);ar[2]='1';r=AZ.expected(bfd,afd,ofd,ar,code,AX.FULL if code!=8 else (1,1,0,0));v(r,2560 if code else 0,ar,9)
   ar=list(args);ar[2]='2560' if code==10 else '0';ar[5]=str(int(ar[5])^1);r=AZ.expected(bfd,afd,ofd,ar,code,AX.FULL if code!=8 else (1,1,0,0));v(r,2560 if code else 0,ar,9)
  r=AZ.expected(bfd,afd,ofd,args,8,(1,1,0,0));v(rebuild(r,producer=0,verifier=0),0,c=9);v(rebuild(raw,producer=2560,verifier=2560),2560,c=9)
  ok('fully coherent rehash cannot hide invalid historical/device/child status relationships')
  for idx,val in enumerate(('other','0'*64,'2560','other','0'*64,str(int(args[5])^1),str(int(args[6])^1))):
   ar=list(args);ar[idx]=val;v(ar=ar,c=13)
  for s in (1,9,2560,65535):v(s=s,c=13)
  ok('every expected context and actual supervisor wait mismatch refused')
  for bad in ('','00','01','-1','+1','65536','18446744073709551616','1x'):v(s=bad,c=1)
  for idx,vals in ((0,('','../x','a'*65)),(1,('0'*63,'A'*64)),(2,('01','65536')),(3,('.','a'*65)),(4,('g'*64,)),(5,('01','18446744073709551616')),(6,('-1',))):
   for val in vals:
    ar=list(args);ar[idx]=val;v(ar=ar,c=1)
  ok('malformed and overflowing invocation refused')
  for fd in (None,bfd,afd):inspect(exe,bfd,afd,fd,args,st,raw,1)
  o.chmod(0o770)
  try:v(c=1)
  finally:o.chmod(0o700)
  other=Path(t)/'other';other.mkdir(mode=0o700);f=os.open(other,os.O_RDONLY|os.O_DIRECTORY)
  try:inspect(exe,bfd,afd,f,args,st,raw,13)
  finally:os.close(f)
  ok('held descriptor ownership, distinction and identity independently checked')
  with tempfile.TemporaryFile() as f:
   f.write(raw);f.seek(0);v(source=f.fileno());f.seek(0);flags=fcntl.fcntl(f,fcntl.F_GETFL);fcntl.fcntl(f,fcntl.F_SETFL,flags|os.O_NONBLOCK);v(source=f.fileno(),c=1)
  ok('blocking regular input accepted and nonblocking input refused')
  for nr in (0,1,436,13):v(c=3,preexec=AI.reject(nr))
  for nr in (257,74,57,73,265,263,91,322):v(preexec=AI.reject(nr,trap=True))
  ok('actual I/O faults fail closed; no target open, sync, fork, lock, link, unlink, chmod or exec')
  for stage in (0,1):
   h=AZ.Barrier(supervisor,[*args,'10'],bfd,afd,ofd,b'',74)
   try:
    if stage:h.next()
    r=AZ.expected(bfd,afd,ofd,args,8,(1,stage+1,stage,stage))
    fcntl.ioctl(h.listener,0xc0182101,struct.pack('<QqiI',h.id,0,-5,0));AZ.stopped(h,10,r);v(r,2560,c=10)
   finally:h.close()
  ok('actual supervised partial sync outcomes independently inspected')
  h=AZ.Barrier(supervisor,[*args,'10'],bfd,afd,ofd,b'',60,True)
  try:
   receipt=os.read(h.rd,65536);assert receipt==raw;os.kill(h.pid,signal.SIGKILL);_,s=os.waitpid(h.pid,0);h.reaped=True;assert s==signal.SIGKILL;v(receipt,s,c=13)
  finally:h.close()
  ok('actual complete envelope followed by supervisor SIGKILL refused')
  for nr in (257,262,17):
   s,r=actual(bfd,afd,ofd,args,10,3,preexec=AI.reject(nr));v(r,s,c=10)
  ar=list(args);ar[4]='0'*64;s,r=actual(bfd,afd,ofd,ar,10,13);v(r,s,ar,10)
  q.unlink();s,r=actual(bfd,afd,ofd,args,10,7);v(r,s,c=10);AJ.place(q,b'x');s,r=actual(bfd,afd,ofd,args,10,9);v(r,s,c=10);q.unlink()
  ok('actual supervised I/O, mismatch, absent and malformed storage outcomes inspected')
  for status,ph in [(3,AT.AQ.ZERO),(9,AT.AQ.ZERO),(12,AT.AQ.ZERO),(13,AT.AQ.ZERO),(8,(1,4,4,4,0))]:
   pkt=AT.AS.expected(bfd,afd,n,tok,status,ph);AU.publish(publisher,bfd,afd,ofd,n,tok,2560,pkt,code=10);ar=AW.args(n,tok,2560,q,pkt);s,r=actual(bfd,afd,ofd,ar,10,10);v(r,s,ar,10);q.unlink()
  ok('all five actual supervised historical non-success records inspected')
  ar=['a'*64,'f'*64,'65535','b'*64,'f'*64,str(2**64-1),str(2**64-1)]
  s,r=actual(bfd,afd,ofd,ar,10,7);v(r,s,ar,10)
  ok('maximum name and identity widths correctly reconstructed')
  (d/n).unlink();(a/n).unlink();v()
  moved=o.with_name('moved');o.rename(moved);o.mkdir(mode=0o700);v()
  ok('inspection historical, independent of current target content and held-directory pathname')
  os.close(bfd);os.close(afd);os.close(ofd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
