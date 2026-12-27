"""Independent supervised envelope oracle and real kernel supervision faults."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,fcntl,select,time,signal,tempfile,resource,importlib.util,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('verify_oracle',ROOT/'r28ar/test.py')
AR=importlib.util.module_from_spec(spec);spec.loader.exec_module(AR)
AQ,AO,AN,H,P,AK,AJ,AI,plan,pub,intent=AR.AQ,AR.AO,AR.AN,AR.H,AR.P,AR.AK,AR.AJ,AR.AI,AR.plan,AR.pub,AR.intent
PINS=tuple(bytes.fromhex(x) for x in ('131a0966ea6b2c630a12376034b775350c05efe17222d627355e09004f1f2709','323f3be7cf2fa52d0e21051e71b90cacc1f053270105319c0f932af94a4fa544'))
def expected(bfd,afd,name,tok,status,phases):
 raw=AQ.expected(bfd,afd,name,tok,status,phases);line=AR.want(raw)
 head=struct.pack('<8s6I32s32s',b'PZWSUP01',1,96,status<<8,0 if status==0 else 10<<8,208,len(line),*PINS)
 body=head+raw+line;return body+hashlib.sha256(body).digest()
def run(exe,bfd,afd,name,tok,code=0,status=0,phases=None,seconds='10',**kw):
 st,out=AR.observed(exe,[name,tok,seconds],bfd,afd,**kw)
 assert st==code<<8,(st,code,out[:100])
 want=expected(bfd,afd,name,tok,status,phases if phases is not None else AQ.FULL if status==0 else AQ.ZERO) if code in (0,10) else b''
 assert out==want,(out[:100],want[:100]);return out
class Barrier(AQ.Barrier):
 def receive(self,timeout):
  item=super().receive(timeout)
  if item is not None:self.tid=item[1]
  return item
class SealBarrier(Barrier):
 def __init__(self,*args,**kw):
  self.seal_calls=[];super().__init__(*args,**kw)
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
   h.reaped=True;assert os.WIFEXITED(st) and os.WEXITSTATUS(st)==code,(st,code)
   assert os.read(h.rd,65536)==want;return
  item=h.receive(.02)
  if item is not None:
   assert item[1]==h.pid,(item,h.pid);h.resume(item[0])
 raise AssertionError('supervisor did not exit')
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);n='bundle';q=d/n;r=a/n
  def install(mode='summary',values=[(1,0,0)]):
   b=H.expected(values,mode);AJ.place(q,b);AJ.place(r,AK.record(d,n,b));return b
  def fresh():return intent(bfd,afd,d,a,n)
  def rec(tok,code=0,status=0,phases=None,**kw):return run(exe,bfd,afd,n,tok,code,status,phases,**kw)
  def env(tok,status=0,phases=None):return expected(bfd,afd,n,tok,status,phases if phases is not None else AQ.FULL if status==0 else AQ.ZERO)
  try:
   b=install();tok=fresh();bs=q.stat();rs=r.stat();proof=r.read_bytes()
   out=rec(tok);assert out==rec(tok);AJ.same(q,b,bs);AJ.same(r,proof,rs)
   ok('exact sealed executor and verifier output envelope, independent digest, raw statuses and repeat bytes')
   rec('0'*64,10,13,preexec=AI.reject(74,trap=True));ok('verified stale token non-success, no sync reached')
   fcntl.flock(afd,fcntl.LOCK_SH|fcntl.LOCK_NB)
   try:rec(tok,10,12);AN.probe(d);AN.probe(a,blocked=True)
   finally:fcntl.flock(afd,fcntl.LOCK_UN)
   ok('verified cooperative busy status, borrowed caller lease preserved')
   AJ.place(q,b'bad');rec(tok,10,9,preexec=AI.reject(74,trap=True));install();tok=fresh()
   ok('verified invalid evidence status, preserved files')
   rec(tok,10,3,preexec=AI.reject(73));ok('verified recovery lease I/O fault status')
   # In executor process, both low placeholders closed then locks use 0,2;
   # journal 3, bundle 6. Parent holds only its own private fds.
   for i,f in enumerate((3,5,6,4),1):
    rec(tok,10,8,(1,i,i-1,i-1,0),preexec=AI.reject(74,16,f))
   assert fresh()==tok;ok('actual failure at every guarded sync stage yields verified uncertain envelope')
   h=Barrier(exe,[n,tok,'10'],bfd,afd,74)
   try:
    assert h.tid!=h.pid;AN.probe(d,blocked=True);AN.probe(a,blocked=True)
    st=q.stat();os.utime(q,ns=(st.st_atime_ns,st.st_mtime_ns+1000000))
    h.finish(10,env(tok,8,(1,1,1,0,0)));assert h.observed==[3],h.observed
   finally:h.close()
   ok('actual mutation during executor sync admitted as uncertainty, not success')
   install();tok=fresh()
   # First and second execveat denial: no external image fallback.
   for f,code in ((7,5),(8,6)):rec(tok,code,preexec=AI.reject(322,16,f))
   ok('both exact sealed child execveat failures suppress envelope')
   for nr,off,val in ((319,None,None),(72,24,1033),(293,None,None),(57,None,None),(436,None,None),(228,None,None)):
    rec(tok,3,preexec=AI.reject(nr,off,val))
   ok('memfd, seal, pipe, fork, descriptor closure and clock failures suppress envelope')
   rec(tok,5,preexec=AI.reject(1,16,1));ok('actual producer delivery failure yields no supervised report')
   # Fault targeting verifier read via receipt FD0, not supervisor private pipes.
   rec(tok,6,preexec=AI.reject(0,16,0));ok('independent verifier input failure suppresses envelope')
   # Parent death and child death checkpoints. Kill actual owned executor
   # during sync or after writing complete receipt before normal exit.
   for nr in (74,60):
    h=Barrier(exe,[n,tok,'10'],bfd,afd,nr)
    try:
     assert h.tid!=h.pid;os.kill(h.tid,signal.SIGKILL);stopped(h,5);AN.probe(d);AN.probe(a)
    finally:h.close()
   ok('actual recovery SIGKILL at sync or post-receipt exit refuses envelope')
   # Kill verifier at its read after recovery, not the parent or executor.
   h=Barrier(exe,[n,tok,'10'],bfd,afd,0)
   try:
    deadline=time.monotonic()+10
    while h.tid==h.pid or h.observed[-1]!=0:
     h.resume(h.id);item=h.receive(max(0,deadline-time.monotonic()));assert item is not None;h.id,_=item
    # AQ may read bundle on fd6, AR reads sealed receipt fd0; parent
    # signalfd and private readers are >=6.
    assert h.tid!=h.pid and h.observed[-1]==0
    os.kill(h.tid,signal.SIGKILL);stopped(h,6);AN.probe(d);AN.probe(a)
   finally:h.close()
   ok('actual independent verifier SIGKILL prevents success')
   for sec,sig,code in (('1',None,4),('10',signal.SIGINT,130),('10',signal.SIGTERM,143)):
    h=Barrier(exe,[n,tok,sec],bfd,afd,74)
    try:
     if sig is not None:os.kill(h.pid,sig)
     stopped(h,code);AN.probe(d);AN.probe(a)
    finally:h.close()
   ok('absolute deadline and SIGINT/SIGTERM cancel owned child at actual sync barrier')
   h=Barrier(exe,[n,tok,'10'],bfd,afd,74)
   try:
    h.crash();deadline=time.monotonic()+5
    while time.monotonic()<deadline:
     try:AN.probe(d);AN.probe(a);break
     except AssertionError:time.sleep(.01)
    else:raise AssertionError('orphan retained lease')
    assert os.read(h.rd,65536)==b''
   finally:h.close()
   ok('supervisor SIGKILL at active sync triggers child parent-death kill and releases leases')
   # Sealed exact child image execution in private descriptor-only chroot;
   # inspect actual memfd at exec notification by /proc when available? No
   # procfs dependency: deny path execve in children is not needed; observe
   # execveat fd and successful seals, test earlier denial.
   h=Barrier(exe,[n,tok,'10'],bfd,afd,322)
   try:h.finish(0,env(tok));assert h.observed==[7,8],h.observed
   finally:h.close()
   ok('two actual sealed execveat calls in no-procfs chroot, exact envelope')
   h=SealBarrier(exe,[n,tok,'10'],bfd,afd,72)
   try:
    h.finish(0,env(tok));assert h.seal_calls==[(f,c) for f in (7,8,9) for c in (1033,1034)],h.seal_calls
   finally:h.close()
   ok('actual add/get seals for both executable images and captured receipt')
   h=SealBarrier(exe,[n,tok,'10'],bfd,afd,72)
   try:
    deadline=time.monotonic()+10
    while h.args!=(9,1033):
     h.resume(h.id);item=h.receive(max(0,deadline-time.monotonic()));assert item is not None;h.id,_=item
    fcntl.ioctl(h.listener,0xc0182101,struct.pack('<QqiI',h.id,0,-1,0));stopped(h,3);AN.probe(d);AN.probe(a)
   finally:h.close()
   ok('captured receipt seal denial after successful recovery suppresses envelope')
   h=Barrier(exe,[n,tok,'10'],bfd,afd,57)
   try:
    h.resume(h.id);item=h.receive(10);assert item is not None and item[1]==h.pid;h.id,_=item
    fcntl.ioctl(h.listener,0xc0182101,struct.pack('<QqiI',h.id,0,-1,0));stopped(h,3)
   finally:h.close()
   ok('second fork denial after producer completion suppresses envelope')
   rec(tok,preexec=lambda:signal.signal(signal.SIGCHLD,signal.SIG_IGN))
   ok('inherited ignored SIGCHLD reset before tracked child wait')
   h=Barrier(exe,[n,tok,'10'],bfd,afd,275,True)
   try:
    # Recovery leases ended with executor. Historical verification/output
    # is not an operation-wide exclusive recovery lease.
    AN.probe(d);AN.probe(a);h.finish(0,env(tok))
   finally:h.close()
   ok('final actual splice only after both owned children ended; historical lease boundary explicit')
   rec(tok,14,preexec=AI.reject(275));ok('output splice failure distinguished from recovery result')
   # Actual full borrowed pipe: nonblocking splice waits under absolute
   # deadline, no flag changes; no bytes appended on timeout with full pipe.
   rd,wr=os.pipe();pid=None
   try:
    cap=fcntl.fcntl(wr,fcntl.F_GETPIPE_SZ);fill=b'Z'*cap;assert os.write(wr,fill)==cap
    flags=fcntl.fcntl(wr,fcntl.F_GETFL);pid=AQ.sink_child(exe,[n,tok,'1'],bfd,afd,wr);AQ.reap(pid,4);pid=None
    assert fcntl.fcntl(wr,fcntl.F_GETFL)==flags
    got=b''
    while len(got)<cap:got+=os.read(rd,cap-len(got))
    assert got==fill;fcntl.fcntl(rd,fcntl.F_SETFL,os.O_NONBLOCK)
    try:os.read(rd,1)
    except BlockingIOError:pass
    else:raise AssertionError('unexpected extra output')
   finally:
    if pid is not None:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
    os.close(rd);os.close(wr)
   ok('actual full output pipe respects deadline and retains borrowed flags')
   rd,wr=os.pipe();os.close(rd)
   try:AQ.reap(AQ.sink_child(exe,[n,tok,'10'],bfd,afd,wr),14)
   finally:os.close(wr)
   ok('actual closed output pipe returns delivery failure')
   for sec in ('','0','01','3601','-1','1x'):
    rec(tok,1,seconds=sec)
   for badtok in ('','a'*63,'A'*64,'a'*65):rec(badtok,1)
   for name in ('','../bundle','a'*65,'.','a/b'):run(exe,bfd,afd,name,tok,1)
   run(exe,bfd,bfd,n,tok,1);run(exe,bfd,None,n,tok,1)
   AN.AL.regular_output(exe,[n,tok,'10'],bfd,afd,Path(t)/'stdout')
   ok('strict timeout name token directory and regular output preflight')
   for mode in ('summary','profile'):
    for vals in ([],[(999999,123456,345678)]*3120):
     install(mode,vals);rec(fresh())
   n='z'*64;q=d/n;r=a/n;install();rec(AO.token(d,a,n))
   ok('both selectors zero and 3120 rows and maximum basename')
  finally:os.close(bfd);os.close(afd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
