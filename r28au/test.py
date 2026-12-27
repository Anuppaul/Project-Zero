"""Native publication oracle and real kernel race/failure tests.""" 
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,fcntl,select,time,signal,tempfile,resource,importlib.util,stat,ctypes as C,socket,array
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('envelope_oracle',ROOT/'r28at/test.py')
AT=importlib.util.module_from_spec(spec);spec.loader.exec_module(AT)
H,P,AI,AJ,AK,AN,AO,plan,produce,intent=AT.H,AT.P,AT.AI,AT.AJ,AT.AK,AT.AN,AT.AO,AT.plan,AT.produce,AT.intent
def observed(exe,args,bfd,afd,ofd,raw=b'',preexec=None,source=None):
 rd,wr=os.pipe();ir,iw=os.pipe() if source is None else (source,None)
 src={i:fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,20) for i,fd in ((0,ir),(1,wr),(4,bfd),(5,afd),(6,ofd)) if fd is not None}
 pid=os.fork()
 if pid==0:
  try:
   for i in (0,1,4,5,6):
    if i in src:os.dup2(src[i],i)
    else:
     try:os.close(i)
     except OSError:pass
   for fd in src.values():os.close(fd)
   for fd in (rd,wr,ir,iw):
    if fd is not None and fd not in (0,1,4,5,6):
     try:os.close(fd)
     except OSError:pass
   if preexec:preexec()
   os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name,*args],{})
  except BaseException:os._exit(111)
 for fd in src.values():os.close(fd)
 os.close(wr)
 if source is None:os.close(ir)
 reaped=False
 try:
  if iw is not None:
   try:os.write(iw,raw)
   except BrokenPipeError:pass
   finally:os.close(iw)
  out=b'';deadline=time.monotonic()+10
  while time.monotonic()<deadline:
   if not select.select([rd],[],[],max(0,deadline-time.monotonic()))[0]:break
   b=os.read(rd,4096)
   if not b:break
   out+=b;assert len(out)<4096
  else:raise AssertionError('output timeout')
  while time.monotonic()<deadline:
   q,st=os.waitpid(pid,os.WNOHANG)
   if q:reaped=True;return st,out
   time.sleep(.001)
  raise AssertionError('wait timeout')
 finally:
  if not reaped:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
  os.close(rd)

def publish(exe,bfd,afd,ofd,n,tok,st,raw,outname='event',code=0,**kw):
 actual,out=observed(exe,[n,tok,str(st),outname],bfd,afd,ofd,raw,**kw)
 assert actual==code<<8,(actual,code,out)
 assert out==(AT.want(raw,int(st)) if code in (0,10) else b''),(out,code)
 return out

def check(q,raw):
 s=q.stat();assert q.read_bytes()==raw and stat.S_IMODE(s.st_mode)==0o600 and s.st_nlink==1 and s.st_uid==os.geteuid()

class Barrier(AT.AQ.Barrier):
 def __init__(self,exe,args,bfd,afd,ofd,raw,nr,parent_only=False):
  self.observed=[];self.nr=nr;self.parent_only=parent_only;self.listener=None;self.reaped=False
  c=C.CDLL(None,use_errno=True);F,G=H.AG.AF.AD.Filter,H.AG.AF.AD.Prog
  if nr==1:
   rows=[(0x20,0,0,0),(0x15,0,3,nr),(0x20,0,0,16),(0x15,0,1,1),(6,0,0,0x7fc00000),(6,0,0,0x7fff0000)]
  else:rows=[(0x20,0,0,0),(0x15,0,1,nr),(6,0,0,0x7fc00000),(6,0,0,0x7fff0000)]
  filt=(F*len(rows))(*(F(*x) for x in rows));pr=G(len(rows),filt);a,b=socket.socketpair();a.settimeout(5)
  ir,iw=os.pipe();os.write(iw,raw);os.close(iw);src0=fcntl.fcntl(ir,fcntl.F_DUPFD_CLOEXEC,20);os.close(ir);src6=fcntl.fcntl(ofd,fcntl.F_DUPFD_CLOEXEC,20);src4=fcntl.fcntl(bfd,fcntl.F_DUPFD_CLOEXEC,20);src5=fcntl.fcntl(afd,fcntl.F_DUPFD_CLOEXEC,20);rd,wr=os.pipe();self.rd=rd
  self.pid=os.fork()
  if self.pid==0:
   try:
    a.close();os.close(rd)
    if c.prctl(38,1,0,0,0):os._exit(111)
    listener=c.syscall(317,1,8,C.byref(pr))
    if listener<0:os._exit(112)
    b.sendmsg([b'L'],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[listener]))]);os.close(listener);b.close()
    os.dup2(src0,0);os.dup2(src6,6);os.close(src0);os.close(src6);os.dup2(wr,1);os.dup2(src4,4);os.dup2(src5,5);os.close(src4);os.close(src5)
    os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name,*args],{})
   except BaseException:os._exit(113)
  b.close();os.close(src0);os.close(src6);os.close(wr);os.close(src4);os.close(src5)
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
 def next(self):
  self.resume(self.id);item=self.receive(5);assert item is not None;self.id=item[0]
 def fail(self,code):
  fcntl.ioctl(self.listener,0xc0182101,struct.pack('<QqiI',self.id,0,-5,0))
  _,st=os.waitpid(self.pid,0);self.reaped=True;assert st==code<<8,(st,code)
  assert os.read(self.rd,65536)==b''
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);o=Path(t)/'output';o.mkdir(mode=0o700);ofd=os.open(o,os.O_RDONLY|os.O_DIRECTORY);n='bundle';q=o/'event'
  b=H.expected([(1,0,0)],'summary');AJ.place(d/n,b);AJ.place(a/n,AK.record(d,n,b))
  tok=intent(bfd,afd,d,a,n);st,raw=produce(bfd,afd,n,tok)
  def run(code=0,packet=raw,status=st,outname='event',**kw):
   return publish(exe,bfd,afd,ofd,n,tok,status,packet,outname,code,**kw)
  def empty():assert not list(o.iterdir()),list(o.iterdir())
  def clear():
   for p in o.iterdir():p.unlink()
  def barrier(nr=74):
   return Barrier(exe,[n,tok,str(st),'event'],bfd,afd,ofd,raw,nr)
  try:
   bs=(d/n).stat();ps=(a/n).stat();proof=(a/n).read_bytes()
   run();check(q,raw);AT.verify(ROOT/'r28at/fixtures/envelope-verify.elf',bfd,afd,n,tok,st,q.read_bytes())
   AJ.same(d/n,b,bs);AJ.same(a/n,proof,ps);clear()
   ok('actual supervisor envelope published exact 0600 bytes independently reread; target unchanged')
   for status,ph in [(3,AT.AQ.ZERO),(9,AT.AQ.ZERO),(12,AT.AQ.ZERO),(13,AT.AQ.ZERO),(8,(1,4,4,4,0))]:
    pkt=AT.AS.expected(bfd,afd,n,tok,status,ph);run(10,pkt,2560);check(q,pkt);clear()
   ok('all supported non-success evidence published distinctly with exit 10')
   for i in range(len(raw)):
    v=bytearray(raw);v[i]^=1;run(9,bytes(v),preexec=AI.reject(257,trap=True))
   empty();ok('all baseline byte corruptions refused before openat staging')
   for i in range(len(raw)):run(9,raw[:i],preexec=AI.reject(257,trap=True))
   for v in (raw+b'x',raw*2):run(9,v)
   empty();ok('all baseline truncations and trailing bytes refused before publication')
   for off in (16,20,32,64,96,304):
    run(9,AT.edit(raw,off,bytes([raw[off]^1])),preexec=AI.reject(257,trap=True))
   run(13,raw,2560,preexec=AI.reject(257,trap=True));empty()
   publish(exe,bfd,afd,ofd,n,'0'*64,st,raw,code=13,preexec=AI.reject(257,trap=True))
   ok('rehash attacks and wrong caller context refused before staging')
   for bad in ('','../event','a/b','a'*65,'.','..','-first'):
    run(1,outname=bad,preexec=AI.reject(257,trap=True))
   for f in (None,bfd,afd):
    publish(exe,bfd,afd,f,n,tok,st,raw,code=1)
   o.chmod(0o770)
   try:run(1)
   finally:o.chmod(0o700)
   empty();ok('strict filename grammar plus distinct explicit owner output directory')
   for kind in ('file','symlink','fifo'):
    if kind=='file':AJ.place(q,b'keep')
    elif kind=='symlink':q.symlink_to('missing')
    else:os.mkfifo(q,0o600)
    old=q.lstat();run(7,preexec=AI.reject(257,trap=True));assert q.lstat()==old
    if kind=='file':assert q.read_bytes()==b'keep'
    clear()
   ok('existing file symlink FIFO all refused without opening or replacement')
   for nr in (257,91,17,265):
    run(3,preexec=AI.reject(nr));empty()
   run(3,preexec=AI.reject(1,16,2));empty()
   ok('actual staging open fchmod write pread and link syscall failures leave no name')
   h=barrier()
   try:
    empty();h.next();check(q,raw);h.next();check(q,raw)
    h.finish(0,AT.want(raw,st));assert h.observed==[2,2,6],h.observed;check(q,raw)
   finally:h.close();clear()
   ok('actual ordered pre-link file, post-link file and directory fsync with exact bytes')
   for stage in range(3):
    h=barrier()
    try:
     for _ in range(stage):h.next()
     h.fail(3 if stage==0 else 8)
     if stage==0:empty()
     else:check(q,raw)
    finally:h.close();clear()
   ok('each actual fsync denial distinguishes prelink failure from postlink uncertainty')
   h=barrier(265)
   try:
    AJ.place(q,b'competitor');old=q.stat();h.finish(7,b'');AJ.same(q,b'competitor',old)
   finally:h.close();clear()
   ok('actual competing name inserted immediately before link preserved')
   h=barrier(265)
   try:
    run();check(q,raw);old=q.stat();h.finish(7,b'');AJ.same(q,raw,old)
   finally:h.close();clear()
   ok('two actual native publishers same basename: winner exact, delayed loser refused')
   for stage in (1,2):
    for mutation in ('bytes','mode','replacement','hardlink','missing'):
     h=barrier()
     try:
      for _ in range(stage):h.next()
      check(q,raw)
      if mutation=='bytes':q.write_bytes(bytes([raw[0]^1])+raw[1:])
      elif mutation=='mode':q.chmod(0o640)
      elif mutation=='replacement':q.rename(o/'old');AJ.place(q,raw)
      elif mutation=='hardlink':os.link(q,o/'other')
      else:q.unlink()
      h.finish(8,b'')
      if mutation=='replacement':assert (o/'old').read_bytes()==raw and q.read_bytes()==raw
      elif mutation=='hardlink':assert q.stat().st_nlink==2
      elif mutation=='missing':empty()
     finally:h.close();clear()
   ok('actual post-link byte mode replacement hardlink and removal races at both sync barriers refused')
   for stage in (0,1,2):
    h=barrier()
    try:
     for _ in range(stage):h.next()
     h.crash();assert os.read(h.rd,65536)==b''
     if stage:check(q,raw);run(7)
     else:empty()
    finally:h.close();clear()
   ok('SIGKILL at every sync boundary preserves visible complete evidence and never replaces')
   # Call after output name has been pinned and directory renamed: held authority wins.
   h=barrier(265);moved=o.with_name('moved')
   try:
    o.rename(moved);o.mkdir(mode=0o700);h.finish(0,AT.want(raw,st));check(moved/'event',raw);empty()
   finally:h.close();o.rmdir();moved.rename(o);clear()
   ok('held output directory authority survives rename; replacement directory untouched')
   h=barrier()
   try:
    h.next();o.chmod(0o770);h.finish(8,b'');check(q,raw)
   finally:h.close();o.chmod(0o700);clear()
   ok('output directory authority permission change after link produces uncertainty')
   run(14,preexec=AI.reject(1,16,1));check(q,raw);clear()
   ok('final report delivery failure separate from completed namespace publication')
   (d/n).unlink();(a/n).unlink();run();check(q,raw);clear()
   ok('historical publication does not reopen missing recovery targets')
   run(outname='x'*64);check(o/('x'*64),raw);clear()
   ok('maximum length output basename')
  finally:os.close(bfd);os.close(afd);os.close(ofd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
