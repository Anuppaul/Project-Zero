"""Independent semantic and byte oracle against the actual native outcome producer."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,resource,importlib.util,json,hashlib,itertools,tempfile,signal,fcntl
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('outcome_oracle',ROOT/'r28ax/test.py')
AX=importlib.util.module_from_spec(spec);spec.loader.exec_module(AX)
AW,AV,AU,AT,H,P,AI,AJ,AK,AN,AO,plan,produce,intent=AX.AW,AX.AV,AX.AU,AX.AT,AX.H,AX.P,AX.AI,AX.AJ,AX.AK,AX.AN,AX.AO,AX.plan,AX.produce,AX.intent
publisher=AX.publisher
resync=ROOT/'r28ax/fixtures/envelope-resync-outcome.elf'
def want(raw,st):
 _,_,_,code,ad,at,co,ch,hist,n,s=struct.unpack_from('<8s10I',raw)
 dev,ino=struct.unpack_from('<2Q',raw,96)
 return json.dumps(dict(verification='resync-outcome-consistent',status=code,admitted=ad,attempted=at,completed=co,checked=ch,historical_wait_status=hist,resync_wait_status=st,name=raw[176:176+n].decode(),stored_name=raw[240:240+s].decode(),expected_device=dev,expected_inode=ino,token=raw[112:144].hex(),envelope_body_sha256=raw[144:176].hex(),record_body_sha256=raw[304:].hex()),separators=(',',':')).encode()+b'\n'
def verify(exe,bfd,afd,ofd,args,st,raw,code=0,**kw):
 actual,out=AU.observed(exe,[*args,str(st)],bfd,afd,ofd,raw,**kw)
 assert actual==code<<8,(actual,code,args,raw.hex(),out)
 assert out==(want(raw,int(st)) if code in (0,10) else b''),(out,want(raw,int(st)) if code in (0,10) else b'')
 return out
def actual(bfd,afd,ofd,args,code=0,phases=None,**kw):
 st,raw=AU.observed(resync,args,bfd,afd,ofd,**kw)
 assert st==code<<8,(st,code)
 assert raw==AX.expected(bfd,afd,ofd,args,code,phases if phases is not None else AX.FULL if code in (0,10) else AX.ZERO)
 return st,raw
def outcome(exe,bfd,afd,ofd,n,tok,st,q,raw,code=0):
 args=AW.args(n,tok,st,q,raw);seen,receipt=actual(bfd,afd,ofd,args,code)
 return verify(exe,bfd,afd,ofd,args,seen,receipt,10 if code else 0)
def edit(raw,off,b):
 body=bytearray(raw[:304]);body[off:off+len(b)]=b
 return bytes(body)+hashlib.sha256(body).digest()
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);o=Path(t)/'events';o.mkdir(mode=0o700);ofd=os.open(o,os.O_RDONLY|os.O_DIRECTORY);n='bundle';q=o/'event'
  b=H.expected([(1,0,0)],'summary');AJ.place(d/n,b);AJ.place(a/n,AK.record(d,n,b))
  tok=intent(bfd,afd,d,a,n);hist,envelope=produce(bfd,afd,n,tok)
  AU.publish(publisher,bfd,afd,ofd,n,tok,hist,envelope)
  args=AW.args(n,tok,hist,q,envelope)
  st,raw=actual(bfd,afd,ofd,args)
  def v(r=raw,s=st,ar=args,c=0,**kw):return verify(exe,bfd,afd,ofd,ar,s,r,c,**kw)
  v();ok('actual exit zero and exact native record independently verified')
  for i in range(336):
   r=bytearray(raw);r[i]^=1;v(bytes(r),c=9)
  ok('all 336 single-byte corruptions refused')
  for i in range(336):v(raw[:i],c=9)
  for r in (raw+b'x',raw*2,b'x'*338):v(r,c=9)
  ok('all 336 truncations and trailing input refused')
  for off,val in [(0,b'BADMAGIC'),(8,struct.pack('<I',2)),(12,struct.pack('<I',335)),(40,struct.pack('<I',0)),(44,struct.pack('<I',65)),(176,b'/'),(240,b'.'),(182,b'x'),(245,b'x'),(64,raw[48:64]),(80,raw[48:64]),(36,struct.pack('<I',65536)),(16,struct.pack('<I',14))]:v(edit(raw,off,val),c=9)
  ok('rehashed bad framing, names, padding, duplicate directories and status refused')
  for code in (0,3,7,8,9,10,13):
   ar=list(args);ar[2]='2560' if code==10 else '0'
   valid={AX.FULL} if code in (0,10) else {AX.ZERO,(1,1,0,0),(1,1,1,0),(1,2,1,1),(1,2,2,1)} if code==8 else {AX.ZERO}
   for ph in itertools.product(range(3),range(4),range(4),range(4)):
    r=AX.expected(bfd,afd,ofd,ar,code,ph)
    v(r,code<<8,ar,(10 if code else 0) if ph in valid else 9)
  ok('1344 independently enumerated status-counter combinations')
  for code in (0,8,10):
   ar=list(args);ar[2]='1';r=AX.expected(bfd,afd,ofd,ar,code,AX.FULL if code!=8 else (1,1,0,0));v(r,code<<8,ar,9)
   ar=list(args);ar[2]='2560' if code==10 else '0';ar[5]=str(int(ar[5])^1);r=AX.expected(bfd,afd,ofd,ar,code,AX.FULL if code!=8 else (1,1,0,0));v(r,code<<8,ar,9)
  ok('admitted historical and storage-device inconsistencies refused')
  for idx,val in enumerate(('other','0'*64,'2560','other','0'*64,str(int(args[5])^1),str(int(args[6])^1))):
   ar=list(args);ar[idx]=val;v(ar=ar,c=13)
  for s in (1,9,2560,65535):v(s=s,c=13)
  ok('every explicit expected context and observed wait mismatch refused')
  for bad in ('','00','01','-1','+1','65536','18446744073709551616','1x'):v(s=bad,c=1)
  for idx,vals in ((0,('','../x','a'*65)),(1,('0'*63,'A'*64)),(2,('01','65536')),(3,('.','a'*65)),(4,('g'*64,)),(5,('01','18446744073709551616')),(6,('-1',))):
   for val in vals:
    ar=list(args);ar[idx]=val;v(ar=ar,c=1)
  ok('malformed and overflowing invocation rejected')
  for fd in (None,bfd,afd):verify(exe,bfd,afd,fd,args,st,raw,1)
  o.chmod(0o770)
  try:v(c=1)
  finally:o.chmod(0o700)
  other=Path(t)/'other';other.mkdir(mode=0o700);f=os.open(other,os.O_RDONLY|os.O_DIRECTORY)
  try:verify(exe,bfd,afd,f,args,st,raw,13)
  finally:os.close(f)
  ok('held descriptor ownership, distinction and identity independently checked')
  with tempfile.TemporaryFile() as f:
   f.write(raw);f.seek(0);v(source=f.fileno());f.seek(0);flags=fcntl.fcntl(f,fcntl.F_GETFL);fcntl.fcntl(f,fcntl.F_SETFL,flags|os.O_NONBLOCK);v(source=f.fileno(),c=1)
  ok('blocking regular input accepted and nonblocking input rejected')
  for nr in (0,1,436,13):v(c=3,preexec=AI.reject(nr))
  ok('actual input, output and setup faults fail closed')
  for nr in (257,74,57,73,265,263,91,322):v(preexec=AI.reject(nr,trap=True))
  ok('no target open, sync, fork, lock, link, unlink, chmod or exec')
  for stage in (0,1):
   h=AX.Barrier(resync,args,bfd,afd,ofd,b'',74)
   try:
    if stage:h.next()
    r=AX.expected(bfd,afd,ofd,args,8,(1,stage+1,stage,stage));h.fail(8,r);v(r,8<<8,c=10)
   finally:h.close()
  for index in (2,3):
   h=AX.Barrier(resync,args,bfd,afd,ofd,b'',17)
   try:
    for _ in range(index):h.next()
    r=AX.expected(bfd,afd,ofd,args,8,(1,index-1,index-1,index-2));h.fail(8,r);v(r,8<<8,c=10)
   finally:h.close()
  ok('actual four partial sync outcomes verified with observed non-success exits')
  h=AX.Barrier(resync,args,bfd,afd,ofd,b'',60)
  try:
   receipt=os.read(h.rd,65536);assert receipt==raw;os.kill(h.pid,signal.SIGKILL);_,s=os.waitpid(h.pid,0);h.reaped=True;assert s==signal.SIGKILL;v(receipt,s,c=13)
  finally:h.close()
  ok('actual complete record followed by SIGKILL rejected')
  for nr in (257,262,17):
   s,r=actual(bfd,afd,ofd,args,3,preexec=AI.reject(nr));v(r,s,c=10)
  ar=list(args);ar[4]='0'*64;s,r=actual(bfd,afd,ofd,ar,13);v(r,s,ar,10)
  q.unlink();s,r=actual(bfd,afd,ofd,args,7);v(r,s,c=10)
  AJ.place(q,b'x');s,r=actual(bfd,afd,ofd,args,9);v(r,s,c=10)
  q.unlink();ok('actual I/O, mismatch, absent and corrupted storage outcomes verified')
  for status,ph in [(3,AT.AQ.ZERO),(9,AT.AQ.ZERO),(12,AT.AQ.ZERO),(13,AT.AQ.ZERO),(8,(1,4,4,4,0))]:
   pkt=AT.AS.expected(bfd,afd,n,tok,status,ph);AU.publish(publisher,bfd,afd,ofd,n,tok,2560,pkt,code=10);ar=AW.args(n,tok,2560,q,pkt);s,r=actual(bfd,afd,ofd,ar,10);v(r,s,ar,10);q.unlink()
  ok('all five historical non-success records independently verified')
  ar=['a'*64,'f'*64,'65535','b'*64,'f'*64,str(2**64-1),str(2**64-1)]
  r=AX.expected(bfd,afd,ofd,ar,13,AX.ZERO);v(r,13<<8,ar,10)
  ok('maximum names, unsigned identities and historical status correctly formatted')
  (d/n).unlink();(a/n).unlink();v()
  moved=o.with_name('moved');o.rename(moved);o.mkdir(mode=0o700);v()
  ok('verification independent of current target files and held-directory pathname')
  os.close(bfd);os.close(afd);os.close(ofd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
