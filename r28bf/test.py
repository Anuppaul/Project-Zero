"""External oracle for native workflow coordinator."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,os,sys,json,resource,tempfile,fcntl,struct,signal,time,select
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('prior', ROOT/'r28bd/test.py')
BD=importlib.util.module_from_spec(spec);spec.loader.exec_module(BD)
H,P,AI,AJ,AK,AN,AT,AU,AV,AW,BA,BB,BC=BD.H,BD.P,BD.AI,BD.AJ,BD.AK,BD.AN,BD.AT,BD.AU,BD.AV,BD.AW,BD.BA,BD.BB,BD.BC
def read_exact(path):
 fd=os.open(path,os.O_RDONLY|os.O_NOATIME|os.O_NOFOLLOW)
 try:
  with os.fdopen(fd,"rb",closefd=False) as f:return f.read()
 finally:os.close(fd)
class Gate(BB.Barrier):
 def receive(self,timeout):
  item=super().receive(timeout)
  if item is not None:self.tid=item[1]
  return item
class SealGate(Gate):
 def __init__(self,*a,**kw):
  self.commands=[];super().__init__(*a,**kw)
 def receive(self,timeout):
  if not select.select([self.listener],[],[],timeout)[0]:return
  req=bytearray(80)
  try:fcntl.ioctl(self.listener,0xc0502100,req,True)
  except FileNotFoundError:return
  id,tid,flags,nr,arch,ip,fd,cmd,arg=struct.unpack_from('<QIIiIQQQQ',req)
  assert nr==72
  if tid==self.pid and cmd in (1033,1034):self.commands.append((fd,cmd,arg))
  return id,tid
def drain(h,code):
 deadline=time.monotonic()+12
 while time.monotonic()<deadline:
  pid,st=os.waitpid(h.pid,os.WNOHANG)
  if pid:
   h.reaped=True;assert st==code<<8,(st,code)
   return os.read(h.rd,65536)
  item=h.receive(.02)
  if item is not None:h.resume(item[0])
 raise AssertionError("coordinator did not exit")
def reject(h):
 fcntl.ioctl(h.listener,0xc0182101,struct.pack("<QqiI",h.id,0,-5,0))
def run(exe,fd,afd,ofd,pfd,ctx,name,code=0,seconds='10',**kw):
 return BB.observed(exe,[*ctx,name,seconds],fd,afd,ofd,pfd,**kw)
def outcome(exe,fd,afd,ofd,pfd,ctx,target,code=0):
 st,out=run(exe,fd,afd,ofd,pfd,ctx,target.name,code)
 assert st==code<<8,(st,code,out)
 raw=read_exact(target)
 BA.inspect(ROOT/'r28ba/fixtures/supervised-resync-inspect.elf',fd,afd,ofd,ctx,st,raw,code)
 assert out==BD.want(target,raw,st),(out,BD.want(target,raw,st))
 assert BC.inspect(BD.inspector,fd,afd,ofd,pfd,ctx,st,target,raw,code)
 BB.check(target,raw)
 return raw,out
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as tmp:
  d,a,fd,afd=AK.dirs(tmp);events=Path(tmp)/'events';events.mkdir(mode=0o700);ofd=os.open(events,os.O_RDONLY|os.O_DIRECTORY)
  pub=Path(tmp)/'published';pub.mkdir(mode=0o700);pfd=os.open(pub,os.O_RDONLY|os.O_DIRECTORY)
  n='bundle';q=events/'event';target=pub/'final'
  raw=H.expected([(1,0,0)],'summary');AJ.place(d/n,raw);AJ.place(a/n,AK.record(d,n,raw))
  tok=BD.intent(fd,afd,d,a,n);st,pkt=BD.produce(fd,afd,n,tok);AU.publish(BD.publisher,fd,afd,ofd,n,tok,st,pkt)
  ctx=AW.args(n,tok,st,q,pkt)
  original=[(AV.meta(x),read_exact(x)) for x in (d/n,a/n,q)]
  outcome(exe,fd,afd,ofd,pfd,ctx,target)
  assert [(AV.meta(x),read_exact(x)) for x in (d/n,a/n,q)]==original
  ok('native four-stage coordinator successful outcome exact independent output and file')
  # Oracle checks exact actual inner record/status, not just final report.
  expected=BD.AZ.expected(fd,afd,ofd,ctx,0,BD.AX.FULL)
  assert read_exact(target)==expected
  before=AV.meta(target)
  def invoke(code=0,name='final',ar=ctx,**kw):
   st,out=run(exe,fd,afd,ofd,pfd,ar,name,code,**kw)
   assert st==code<<8,(st,code,ar,out)
   if code not in (0,10):assert out==b''
   return out
  def clear():
   if target.exists():target.unlink()
  def gate(nr,seconds='10',parent_only=False):
   return Gate(exe,[*ctx,'final',seconds],fd,afd,ofd,pfd,b'',nr,parent_only)
  invoke(6);assert AV.meta(target)==before and read_exact(target)==expected;clear()
  ok('existing output refused without replacement by coordinator')
  for i,bad in ((0,'../wrong'),(1,'A'*64),(2,'01'),(3,'a/b'),(4,'0'*63),(5,'18446744073709551616'),(6,'-1')):
   ar=list(ctx);ar[i]=bad;invoke(1,ar=ar)
  for name in ('','.','a/b','-x','x'*65):invoke(1,name=name)
  for seconds in ('','0','01','3601','-1','1x'):invoke(1,seconds=seconds)
  assert not target.exists();ok('strict canonical invocation and seconds bounds')
  for other in (fd,afd,ofd,None):
   st,out=run(exe,fd,afd,ofd,other,ctx,'final');assert (st,out)==(256,b'')
  pub.chmod(0o770)
  try:invoke(1)
  finally:pub.chmod(0o700)
  ok('four distinct owner-only directory authorities before any child')
  for nr in (319,293,57,436,228):invoke(3,preexec=AI.reject(nr))
  for cmd in (1033,1034):invoke(3,preexec=AI.reject(72,24,cmd))
  assert not target.exists();ok('memfd, seal, pipe, fork, closure and deadline setup faults')
  # Outer child execveat followed by two embedded supervisor children,
  # then BB, BC and BD; fail each coordinator child explicitly.
  for index,code,exists in ((0,5,False),(3,6,False),(4,7,True),(5,8,True)):
   h=gate(322)
   try:
    for _ in range(index):h.next()
    h.fail(code);assert target.exists()==exists
    if exists:assert read_exact(target)==expected
   finally:h.close();clear()
  ok('actual four pinned child exec denials preserve only already-linked evidence')
  for index in (0,1):
   h=gate(74)
   try:
    for _ in range(index):h.next()
    reject(h);out=drain(h,10)
    want=BD.AZ.expected(fd,afd,ofd,ctx,8,(1,index+1,index,index))
    assert read_exact(target)==want and out==BD.want(target,want,2560)
   finally:h.close();clear()
  ok('actual first two fsync faults propagate verified non-success without false success')
  for index,code,exists in ((2,6,False),(3,6,True),(4,6,True),(5,8,True),(6,8,True)):
   h=gate(74)
   try:
    for _ in range(index):h.next()
    h.fail(code);assert target.exists()==exists
    if exists:assert read_exact(target)==expected
   finally:h.close();clear()
  ok('actual publication and final resync fsync failures stop at correct stage')
  # At BC exec entry replace the published file with a different valid
  # envelope; BC must refuse malformed bytes or mismatched context.
  h=gate(322)
  try:
   for _ in range(4):h.next()
   orig=read_exact(target);target.write_bytes(bytes([orig[0]^1])+orig[1:])
   h.finish(7,b'');assert read_exact(target)!=orig
  finally:h.close();clear()
  ok('stored mutation before independent admission suppresses final resync')
  h=gate(322)
  try:
   for _ in range(5):h.next()
   target.rename(pub/'old');AJ.place(target,expected)
   h.finish(8,b'');assert read_exact(target)==expected
  finally:h.close();clear();(pub/'old').unlink()
  ok('same-byte inode substitution after native inspection refused by final native resync')
  for sig,code in ((signal.SIGINT,130),(signal.SIGTERM,143)):
   h=gate(322)
   try:os.kill(h.pid,sig);assert drain(h,code)==b'';assert not target.exists()
   finally:h.close()
  ok('actual SIGINT and SIGTERM cancellation with owned-child cleanup')
  h=gate(322,'1')
  try:
   time.sleep(1.2);assert drain(h,4)==b'';assert not target.exists()
  finally:h.close()
  ok('absolute deadline while sealed child exec held')
  h=gate(322)
  try:h.crash();assert os.read(h.rd,65536)==b'';assert not target.exists()
  finally:h.close()
  ok('actual parent SIGKILL while child held no report')
  h=gate(275,parent_only=True)
  try:
   h.fail(14);assert read_exact(target)==expected
  finally:h.close();clear()
  ok('final coordinator delivery failure preserves checked publication')
  # Actual non-success historical outcome, from recovery supervisor held
  # under exclusive leases, not synthetic receipt.
  import fcntl as fl
  lock=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
  try:
   fl.flock(lock,fl.LOCK_EX|fl.LOCK_NB)
   bst,bpkt=BD.produce(fd,afd,n,'0'*64,10,12)
  finally:os.close(lock)
  AU.publish(BD.publisher,fd,afd,ofd,n,'0'*64,bst,bpkt,'busy',10)
  bctx=AW.args(n,'0'*64,bst,events/'busy',bpkt)
  payload,out=outcome(exe,fd,afd,ofd,pfd,bctx,target,10)
  assert payload==BD.AZ.expected(fd,afd,ofd,bctx,10,BD.AX.FULL)
  ok('actual exclusive-lease busy historical outcome remains non-success exit 10')
  clear()
  h=SealGate(exe,[*ctx,'final','10'],fd,afd,ofd,pfd,b'',72,True)
  try:
   h.resume(h.id);out=drain(h,0)
   assert out==BD.want(target,expected,0)
   assert len(h.commands)==10,h.commands
   for i in range(0,10,2):
    f,c,m=h.commands[i];g,k,_=h.commands[i+1]
    assert f==g and (c,m,k)==(1033,15,1034)
   assert len({x[0] for x in h.commands[::2]})==5
  finally:h.close();clear()
  ok('actual four executable and receipt memfd seal mask operations verified')
  h=gate(60,parent_only=True)
  try:
   assert os.read(h.rd,65536)==BD.want(target,expected,0)
   h.crash()
  finally:h.close();clear()
  ok('full report followed by real SIGKILL distinguished from normal coordinator exit')
  long=pub/('z'*64);payload,_=outcome(exe,fd,afd,ofd,pfd,ctx,long)
  assert payload==expected;long.unlink()
  ok('maximum publication name exact native report and preservation')
  for f in (fd,afd,ofd,pfd):os.close(f)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
