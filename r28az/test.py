"""Independent exact supervised resync envelope oracle and real kernel barriers."""
if not __debug__:raise RuntimeError('Assertions required')
import errno,os,sys,struct,resource,importlib.util,hashlib,fcntl,signal,tempfile,time,select
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('resync_verifier',ROOT/'r28ay/test.py')
AY=importlib.util.module_from_spec(spec);spec.loader.exec_module(AY)
AX,AW,AU,AV,AT,H,P,AI,AJ,AK,AN,AO,plan,produce,intent,publisher=AY.AX,AY.AW,AY.AU,AY.AV,AY.AT,AY.H,AY.P,AY.AI,AY.AJ,AY.AK,AY.AN,AY.AO,AY.plan,AY.produce,AY.intent,AY.publisher
PINS=tuple(bytes.fromhex(x) for x in ('c11372951a442b0839cf4ba99774b2e0e64c6a3d43a2cdf5eefca2fea5481c7c','90fa174fedd09056b097d2b5a4dc62747a472818b7faa977b351ae0b4be2a703'))
assert all(hashlib.sha256((ROOT/p).read_bytes()).digest()==pin for p,pin in zip(('r28ax/fixtures/envelope-resync-outcome.elf','r28ay/fixtures/resync-outcome-verify.elf'),PINS))
def expected(bfd,afd,ofd,args,status,phases):
 raw=AX.expected(bfd,afd,ofd,args,status,phases);line=AY.want(raw,status<<8)
 head=struct.pack('<8s6I32s32s',b'PZRSSUP1',1,96,status<<8,0 if status==0 else 2560,336,len(line),*PINS)
 body=head+raw+line;return body+hashlib.sha256(body).digest()
def run(exe,bfd,afd,ofd,args,code=0,status=0,phases=None,seconds='10',**kw):
 st,out=AU.observed(exe,[*args,seconds],bfd,afd,ofd,**kw)
 assert st==code<<8,(st,code,out[:100],args)
 want=expected(bfd,afd,ofd,args,status,phases if phases is not None else AX.FULL if status in (0,10) else AX.ZERO) if code in (0,10) else b''
 assert out==want,(out[:100],want[:100]);return out
def outcome(exe,bfd,afd,ofd,n,tok,st,q,raw,code=0):
 return run(exe,bfd,afd,ofd,AW.args(n,tok,st,q,raw),10 if code else 0,code)
class Barrier(AU.Barrier):
 def receive(self,timeout):
  item=super().receive(timeout)
  if item is not None:self.tid=item[1]
  return item
class SealBarrier(Barrier):
 def __init__(self,*args,**kw):self.seal_calls=[];super().__init__(*args,**kw)
 def receive(self,timeout):
  if not select.select([self.listener],[],[],timeout)[0]:return
  req=bytearray(80)
  try:fcntl.ioctl(self.listener,0xc0502100,req,True)
  except FileNotFoundError:return
  id,tid,flags,nr,arch,ip,fd,cmd=struct.unpack_from('<QIIiIQQQ',req)
  assert nr==72;self.tid=tid;self.args=(fd,cmd)
  if cmd in (1033,1034):self.seal_calls.append(self.args)
  return id,tid
def stopped(h,code,want=b'',limit=6):
 deadline=time.monotonic()+limit
 while time.monotonic()<deadline:
  pid,st=os.waitpid(h.pid,os.WNOHANG)
  if pid:
   h.reaped=True;assert st==code<<8,(st,code)
   assert os.read(h.rd,65536)==want;return
  item=h.receive(.02)
  if item is not None:h.resume(item[0])
 raise AssertionError('supervisor did not exit')
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);o=Path(t)/'events';o.mkdir(mode=0o700);ofd=os.open(o,os.O_RDONLY|os.O_DIRECTORY);n='bundle';q=o/'event'
  b=H.expected([(1,0,0)],'summary');AJ.place(d/n,b);AJ.place(a/n,AK.record(d,n,b))
  tok=intent(bfd,afd,d,a,n);hist,packet=produce(bfd,afd,n,tok)
  AU.publish(publisher,bfd,afd,ofd,n,tok,hist,packet)
  args=AW.args(n,tok,hist,q,packet)
  def rec(code=0,status=0,phases=None,ar=args,**kw):return run(exe,bfd,afd,ofd,ar,code,status,phases,**kw)
  def env(status=0,phases=None,ar=args):return expected(bfd,afd,ofd,ar,status,phases if phases is not None else AX.FULL if status in (0,10) else AX.ZERO)
  def barrier(nr,seconds='10',cls=Barrier,parent_only=False):return cls(exe,[*args,seconds],bfd,afd,ofd,b'',nr,parent_only)
  before=AV.meta(q);assert rec()==rec();assert AV.meta(q)==before
  ok('exact supervised native envelope, actual child waits, both pins and repeat bytes')
  ar=list(args);ar[4]='0'*64;rec(10,13,ar=ar,preexec=AI.reject(74,trap=True))
  for nr in (257,262,17):rec(10,3,preexec=AI.reject(nr))
  ok('actual pre-admission mismatch and I/O refusal independently verified')
  for stage in (0,1):
   h=barrier(74)
   try:
    assert h.tid!=h.pid
    if stage:h.next()
    fcntl.ioctl(h.listener,0xc0182101,struct.pack('<QqiI',h.id,0,-5,0))
    stopped(h,10,env(8,(1,stage+1,stage,stage)))
   finally:h.close()
  ok('actual both sync faults produce verified uncertainty envelope')
  for index in (2,3):
   h=barrier(17)
   try:
    for _ in range(index):h.next()
    fcntl.ioctl(h.listener,0xc0182101,struct.pack('<QqiI',h.id,0,-5,0))
    stopped(h,10,env(8,(1,index-1,index-1,index-2)))
   finally:h.close()
  ok('actual post-sync read faults retain completed but unchecked stages')
  for nr in (319,293,57,436,228):rec(3,preexec=AI.reject(nr))
  rec(3,preexec=AI.reject(72,24,1033))
  ok('memfd, pipe, fork, descriptor closure, clock and seal faults fail closed')
  for fd,code in ((8,5),(9,6)):rec(code,preexec=AI.reject(322,16,fd))
  rec(5,preexec=AI.reject(1,16,1));rec(6,preexec=AI.reject(0,16,0))
  ok('both sealed exec failures and child delivery/input failures suppress envelope')
  for nr in (74,60):
   h=barrier(nr)
   try:
    assert h.tid!=h.pid;os.kill(h.tid,signal.SIGKILL);stopped(h,5)
   finally:h.close()
  ok('actual producer killed during sync or after receipt before exit refused')
  h=barrier(0)
  try:
   deadline=time.monotonic()+10
   while h.tid==h.pid or h.observed[-1]!=0:
    h.next();assert time.monotonic()<deadline
   os.kill(h.tid,signal.SIGKILL);stopped(h,6)
  finally:h.close()
  ok('actual verifier SIGKILL refuses supervision envelope')
  for sec,sig,code in (('1',None,4),('10',signal.SIGINT,130),('10',signal.SIGTERM,143)):
   h=barrier(74,sec)
   try:
    if sig:os.kill(h.pid,sig)
    stopped(h,code)
   finally:h.close()
  ok('deadline and SIGINT/SIGTERM cancel actual owned resync child')
  h=barrier(74)
  try:
   child=h.tid;h.crash();assert os.read(h.rd,65536)==b''
   # The held notification becomes invalid after parent-death child kill.
   deadline=time.monotonic()+5
   while time.monotonic()<deadline:
    try:fcntl.ioctl(h.listener,0x40082102,struct.pack('<Q',h.id))
    except OSError as e:
     assert e.errno==errno.ENOENT,e;break
    time.sleep(.01)
   else:raise AssertionError('orphan notification still live')
  finally:h.close()
  ok('actual supervisor death cancels active child via parent-death guard')
  h=barrier(322)
  try:h.finish(0,env());assert h.observed==[8,9],h.observed
  finally:h.close()
  ok('both actual sealed execveat paths in no-procfs chroot')
  h=barrier(72,cls=SealBarrier)
  try:h.finish(0,env());assert h.seal_calls==[(f,c) for f in (8,9,10) for c in (1033,1034)],h.seal_calls
  finally:h.close()
  ok('actual add and get seals on both executable memfds and receipt')
  h=barrier(72,cls=SealBarrier)
  try:
   while h.args!=(10,1033):h.next()
   fcntl.ioctl(h.listener,0xc0182101,struct.pack('<QqiI',h.id,0,-1,0));stopped(h,3)
  finally:h.close()
  h=barrier(57)
  try:
   h.next();fcntl.ioctl(h.listener,0xc0182101,struct.pack('<QqiI',h.id,0,-1,0));stopped(h,3)
  finally:h.close()
  ok('receipt seal and second fork failures after producer completion fail closed')
  rec(preexec=lambda:signal.signal(signal.SIGCHLD,signal.SIG_IGN))
  rec(14,preexec=AI.reject(275))
  ok('inherited SIGCHLD ignore reset; final splice failure distinct')
  for sec in ('','0','01','3601','-1','1x'):rec(1,seconds=sec)
  for i,val in ((0,'../x'),(1,'A'*64),(2,'65536'),(3,'.'),(4,'g'*64),(5,'01'),(6,'18446744073709551616')):
   ar=list(args);ar[i]=val;rec(1,ar=ar,preexec=AI.reject(57,trap=True))
  for fd in (None,bfd,afd):run(exe,bfd,afd,fd,args,1)
  o.chmod(0o770)
  try:rec(1)
  finally:o.chmod(0o700)
  ok('strict all argument and three-directory preflight before child launch')
  h=barrier(322)
  try:
   h.next();o.chmod(0o770)
   h.finish(6,b'')
  finally:o.chmod(0o700);h.close()
  ok('authority mutation before verifier child admission prevents envelope')
  rd,wr=os.pipe();os.close(rd)
  try:AT.AQ.reap(AX.sink_child(exe,[*args,'10'],bfd,afd,ofd,wr),14)
  finally:os.close(wr)
  rd,wr=os.pipe()
  try:
   cap=fcntl.fcntl(wr,fcntl.F_GETPIPE_SZ);fill=b'Z'*cap;assert os.write(wr,fill)==cap
   flags=fcntl.fcntl(wr,fcntl.F_GETFL);AT.AQ.reap(AX.sink_child(exe,[*args,'1'],bfd,afd,ofd,wr),4)
   assert fcntl.fcntl(wr,fcntl.F_GETFL)==flags;assert os.read(rd,cap)==fill
  finally:os.close(rd);os.close(wr)
  rd,wr=os.pipe()
  try:
   flags=fcntl.fcntl(wr,fcntl.F_GETFL)|os.O_NONBLOCK;fcntl.fcntl(wr,fcntl.F_SETFL,flags)
   AT.AQ.reap(AX.sink_child(exe,[*args,'10'],bfd,afd,ofd,wr,True),1)
   assert fcntl.fcntl(wr,fcntl.F_GETFL)==flags
  finally:os.close(rd);os.close(wr)
  ok('actual closed full and nonblocking output pipes fail without changing borrowed flags')
  q.unlink();rec(10,7);AJ.place(q,b'x');rec(10,9)
  q.unlink();ok('actual absent and malformed target outcomes verified')
  for status,ph in [(3,AT.AQ.ZERO),(9,AT.AQ.ZERO),(12,AT.AQ.ZERO),(13,AT.AQ.ZERO),(8,(1,4,4,4,0))]:
   pkt=AT.AS.expected(bfd,afd,n,tok,status,ph);AU.publish(publisher,bfd,afd,ofd,n,tok,2560,pkt,code=10);ar=AW.args(n,tok,2560,q,pkt);rec(10,10,ar=ar);q.unlink()
  ok('all five historical non-success outcomes independently supervised')
  ar=['a'*64,'f'*64,'65535','b'*64,'f'*64,str(2**64-1),str(2**64-1)];rec(10,7,ar=ar)
  ok('maximum argument widths and JSON report bound')
  os.close(bfd);os.close(afd);os.close(ofd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
