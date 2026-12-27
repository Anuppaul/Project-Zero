"""External oracle for operation-lifetime cooperative directory leases."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,tempfile,stat,subprocess as sp,importlib.util,json,signal,resource,socket,array,fcntl,ctypes as C,struct,select,time
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('unified_oracle',ROOT/'r28am/test.py')
AM=importlib.util.module_from_spec(spec);spec.loader.exec_module(AM)
AL,AK,AJ,AI,H,P=AM.AL,AM.AK,AM.AJ,AM.AI,AM.H,AM.P
def inventory(exe,bfd,afd,entries=None,code=0,**kw):
 p,a=AK.spawn(exe,[],bfd,afd,**kw)
 try:
  out,err=p.communicate(timeout=45);assert p.returncode==code and not err,(p.returncode,code,out[:500],err)
  want=AM.expected(entries).replace(b'observed-stable',b'leased-observed-stable') if code==0 else b''
  assert out==want,(out[:500],want[:500]);assert a.recv(1)==b''
 finally:P.cleanup(p,a)
def launch(pub,bfd,afd,name='bundle',mode='summary',**kw):return AK.launch(pub,bfd,afd,mode,name,**kw)
def publisher_status(pub,bfd,afd,code,name='bundle',**kw):
 p,a=launch(pub,bfd,afd,name,**kw)
 try:P.finish(p,code);assert a.recv(1)==b''
 finally:P.cleanup(p,a)
def probe(directory,mode=fcntl.LOCK_EX,blocked=False):
 fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY)
 try:
  try:fcntl.flock(fd,mode|fcntl.LOCK_NB)
  except BlockingIOError:assert blocked
  else:assert not blocked
 finally:os.close(fd)
class Held:
 """Kernel notification barrier; no injected native runtime code."""
 def __init__(self,exe,args,bfd,afd,nr,parent_only=False):
  self.nr=nr;self.parent_only=parent_only;self.listener=None;self.reaped=False
  c=C.CDLL(None,use_errno=True);F,G=H.AG.AF.AD.Filter,H.AG.AF.AD.Prog
  if nr==1:
   rows=[(0x20,0,0,0),(0x15,0,3,nr),(0x20,0,0,16),(0x15,0,1,1),(6,0,0,0x7fc00000),(6,0,0,0x7fff0000)]
  else:rows=[(0x20,0,0,0),(0x15,0,1,nr),(6,0,0,0x7fc00000),(6,0,0,0x7fff0000)]
  filt=(F*len(rows))(*(F(*x) for x in rows));pr=G(len(rows),filt);a,b=socket.socketpair();a.settimeout(5)
  src4=fcntl.fcntl(bfd,fcntl.F_DUPFD_CLOEXEC,20);src5=fcntl.fcntl(afd,fcntl.F_DUPFD_CLOEXEC,20);rd,wr=os.pipe();self.rd=rd
  self.pid=os.fork()
  if self.pid==0:
   try:
    a.close();os.close(rd)
    if c.prctl(38,1,0,0,0):os._exit(111)
    listener=c.syscall(317,1,8,C.byref(pr))
    if listener<0:os._exit(112)
    b.sendmsg([b'L'],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[listener]))]);os.close(listener);b.close()
    os.dup2(wr,1);os.dup2(src4,4);os.dup2(src5,5);os.close(src4);os.close(src5)
    os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name,*args],{})
   except BaseException:os._exit(113)
  b.close();os.close(wr);os.close(src4);os.close(src5)
  try:
   msg,anc,_,_=a.recvmsg(1,socket.CMSG_SPACE(4));assert msg==b'L'
   for level,typ,data in anc:
    if level==socket.SOL_SOCKET and typ==socket.SCM_RIGHTS:self.listener=struct.unpack('i',data[:4])[0]
   assert self.listener is not None
   deadline=time.monotonic()+10
   while time.monotonic()<deadline:
    item=self.receive(.05)
    if item is None:continue
    self.id,tid=item
    if not parent_only or tid==self.pid:return
    self.resume(self.id)
   raise AssertionError('notification barrier timeout')
  except BaseException:self.close();raise
  finally:a.close()
 def receive(self,timeout):
  if not select.select([self.listener],[],[],timeout)[0]:return
  req=bytearray(80)
  try:fcntl.ioctl(self.listener,0xc0502100,req,True)
  except FileNotFoundError:return
  id,tid,flags,nr,arch,ip,arg=struct.unpack_from('<QIIiIQQ',req);assert nr==self.nr
  return id,tid
 def resume(self,id):
  try:fcntl.ioctl(self.listener,0xc0182101,struct.pack('<QqiI',id,0,0,1))
  except FileNotFoundError:pass
 def finish(self,want=b''):
  self.resume(self.id);deadline=time.monotonic()+15
  while time.monotonic()<deadline:
   pid,st=os.waitpid(self.pid,os.WNOHANG)
   if pid:
    self.reaped=True;assert os.WIFEXITED(st) and os.WEXITSTATUS(st)==0,st
    assert os.read(self.rd,65536)==want;return
   item=self.receive(.05)
   if item is not None:self.resume(item[0])
  raise AssertionError('held operation did not finish')
 def crash(self):
  os.kill(self.pid,signal.SIGKILL);_,st=os.waitpid(self.pid,0);self.reaped=True
  assert os.WIFSIGNALED(st) and os.WTERMSIG(st)==signal.SIGKILL
 def close(self):
  if not self.reaped:
   try:os.kill(self.pid,signal.SIGKILL);os.waitpid(self.pid,0)
   except ProcessLookupError:pass
   self.reaped=True
  if self.listener is not None:os.close(self.listener);self.listener=None
  os.close(self.rd)
def main(pub,rec,inv,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=[]
 def ok(n):out.append(n);print(n,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);p=s=None
  try:
   p,s=launch(pub,bfd,afd);P.D.setup(s);probe(d,blocked=True);probe(a,blocked=True)
   publisher_status(pub,bfd,afd,12,'different');AK.recover(rec,bfd,afd,code=12);inventory(inv,bfd,afd,code=12)
   inventory(inv,afd,bfd,code=12);ok('active publisher exclusive both directory leases, competing operations fail closed')
   with tempfile.TemporaryDirectory() as other:
    d2,a2,b2,a2fd=AK.dirs(other)
    try:inventory(inv,b2,a2fd,{});inventory(inv,b2,afd,code=12);probe(d2);ok('disjoint domains independent, partial acquisition on overlap released')
    finally:os.close(b2);os.close(a2fd)
   # Advisory lease does not prevent an uncooperative direct same-UID write.
   AJ.place(d/'uncooperative',b'not protected');(d/'uncooperative').unlink();ok('advisory protocol does not claim exclusion of uncooperative writes')
   P.E.action(s);P.D.wm(s);P.finish(p,0);probe(d);probe(a)
   b,proof=AK.validate(d,a,'bundle',[(0,0,0)],'summary');AK.recover(rec,bfd,afd);inventory(inv,bfd,afd,{'bundle':(1,1,1)})
   ok('normal exclusive publication and recovery then shared inventory')
   q=d/'bundle';r=a/'bundle';bs=q.stat();rs=r.stat()
   fcntl.flock(afd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   try:
    publisher_status(pub,bfd,afd,12,'other');AK.recover(rec,bfd,afd,code=12);inventory(inv,bfd,afd,code=12);probe(d);probe(a,blocked=True)
   finally:fcntl.flock(afd,fcntl.LOCK_UN)
   probe(a);ok('borrowed exclusive authority lock preserved, second acquisition releases first')
   fcntl.flock(bfd,fcntl.LOCK_SH|fcntl.LOCK_NB)
   try:
    inventory(inv,bfd,afd,{'bundle':(1,1,1)});publisher_status(pub,bfd,afd,12,'other');AK.recover(rec,bfd,afd,code=12);probe(d,blocked=True)
   finally:fcntl.flock(bfd,fcntl.LOCK_UN)
   probe(d);ok('borrowed shared lock not converted or released')
   expected=AM.expected({'bundle':(1,1,1)}).replace(b'observed-stable',b'leased-observed-stable')
   for nr,label,parent_only in ((217,'scanner barrier',False),(1,'final report pipe write barrier',True)):
    h=Held(inv,[],bfd,afd,nr,parent_only)
    try:
     probe(d,fcntl.LOCK_SH);probe(a,fcntl.LOCK_SH);probe(d,blocked=True);probe(a,blocked=True)
     inventory(inv,bfd,afd,{'bundle':(1,1,1)});publisher_status(pub,bfd,afd,12,'other');AK.recover(rec,bfd,afd,code=12)
     h.finish(expected);probe(d);probe(a);ok('shared inventory '+label+' allows reader and excludes writers through completion')
    finally:h.close()
   h=Held(rec,['bundle'],bfd,afd,74)
   try:
    probe(d,blocked=True);probe(a,blocked=True);inventory(inv,bfd,afd,code=12);publisher_status(pub,bfd,afd,12,'other');AK.recover(rec,bfd,afd,code=12)
    h.finish();probe(d);probe(a);ok('exclusive recovery held through actual file sync')
   finally:h.close()
   for exe,args,nr,label in ((rec,['bundle'],74,'recovery'),(inv,[],217,'inventory')):
    h=Held(exe,args,bfd,afd,nr)
    try:h.crash();probe(d);probe(a);AJ.same(q,b,bs);AJ.same(r,proof,rs);ok(label+' SIGKILL releases both leases')
    finally:h.close()
   p2,s2=launch(pub,bfd,afd,'killed')
   try:
    P.D.setup(s2);p2.kill();P.finish(p2,-signal.SIGKILL);probe(d);probe(a);assert not (d/'killed').exists() and not (a/'killed').exists()
    ok('publisher SIGKILL while producer active releases both leases without linked files')
   finally:P.cleanup(p2,s2)
   for exe,args in ((pub,['summary','80','fault']),(rec,['bundle']),(inv,[])):
    pp,aa=AK.spawn(exe,args,bfd,afd,preexec=AI.reject(73))
    try:P.finish(pp,3);probe(d);probe(a)
    finally:P.cleanup(pp,aa)
   ok('flock denial fails closed for all operations and releases leases')
   publisher_status(pub,bfd,afd,3,'fault',preexec=AI.reject(73,16,7));probe(d);probe(a);ok('second exclusive flock denial releases first')
   inventory(inv,bfd,afd,code=3,preexec=AI.reject(322));probe(d);probe(a);ok('sealed inventory child exec failure releases both leases')
   pp,aa=launch(pub,bfd,afd,'uncertain',preexec=AI.reject(74,16,4))
   try:
    P.D.setup(aa);P.E.action(aa);P.D.wm(aa);P.finish(pp,8);probe(d);probe(a)
    AK.validate(d,a,'uncertain',[(0,0,0)],'summary');AK.recover(rec,bfd,afd,'uncertain');probe(d);probe(a);inventory(inv,bfd,afd,{'bundle':(1,1,1),'uncertain':(1,1,1)})
    ok('actual post-link uncertain publication releases lease and recovers')
   finally:P.cleanup(pp,aa)
   pp,aa=launch(pub,bfd,afd,'orphan',preexec=AI.reject(265,32,4,True))
   try:
    P.D.setup(aa);P.E.action(aa);P.D.wm(aa);P.finish(pp,-signal.SIGSYS);probe(d);probe(a)
    assert not (d/'orphan').exists() and (a/'orphan').is_file()
    inventory(inv,bfd,afd,{'bundle':(1,1,1),'orphan':(1,0,0),'uncertain':(1,1,1)})
    (a/'orphan').unlink();ok('actual bundle-link crash releases lease; journal-only state remains visible')
   finally:P.cleanup(pp,aa)
   AJ.same(q,b,bs);AJ.same(r,proof,rs)
   assert sorted(x.name for x in d.iterdir())==sorted(x.name for x in a.iterdir())==['bundle','uncertain'];ok('no lockfiles or other visible residue')
  finally:P.cleanup(p,s);os.close(bfd);os.close(afd)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);p=s=None
  try:
   p,s=launch(pub,bfd,afd);P.D.setup(s);moved=d.with_name('moved');d.rename(moved);d.mkdir(mode=0o700)
   probe(moved,blocked=True);probe(d);P.E.action(s);P.D.wm(s);P.finish(p,0)
   AK.validate(moved,a,'bundle',[(0,0,0)],'summary');inventory(inv,bfd,afd,{'bundle':(1,1,1)});probe(moved);P.nofile(d)
   ok('directory rename retains inode-scoped lease and authority')
  finally:P.cleanup(p,s);os.close(bfd);os.close(afd)
 for mode in ('summary','profile'):
  for kind in ('max','overflow'):
   AK.workflow(pub,rec,mode,kind);ok(mode+' '+kind+' preserved native publication boundary with leases')
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t)
  try:
   entries={}
   for i in range(256):
    n=f'{i:03d}'+'x'*61;AJ.place((d if i%2 else a)/n,b'bad');entries[n]=(0,2,0) if i%2 else (2,0,0)
   inventory(inv,bfd,afd,entries);probe(d);probe(a);ok('256 maximal names under shared operation-lifetime lease')
   for x in list(d.iterdir())+list(a.iterdir()):x.unlink()
   b=H.expected([(1,0,0)],'summary');AJ.place(d/'bundle',b);AJ.place(a/'bundle',AK.record(d,'bundle',b))
   AM.raced(inv,bfd,afd,5,lambda:AJ.place(d/'uncooperative',b));probe(d);probe(a)
   ok('uncooperative mutation detected by retained observed-stability check')
  finally:os.close(bfd);os.close(afd)
 report.write_text('\n'.join(out)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
