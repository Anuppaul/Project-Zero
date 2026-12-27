"""Independent native supervised envelope publication oracle and real barriers.""" 
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,fcntl,select,time,signal,tempfile,resource,importlib.util,stat,ctypes as C,socket,array
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('inspector_oracle',ROOT/'r28ba/test.py')
BA=importlib.util.module_from_spec(spec);spec.loader.exec_module(BA)
AZ,AY,AX,AW,AU,AV,AT,H,P,AI,AJ,AK,AN,AO,plan,produce,intent,publisher=BA.AZ,BA.AY,BA.AX,BA.AW,BA.AU,BA.AV,BA.AT,BA.H,BA.P,BA.AI,BA.AJ,BA.AK,BA.AN,BA.AO,BA.plan,BA.produce,BA.intent,BA.publisher
def observed(exe,args,bfd,afd,ofd,pfd,raw=b'',preexec=None,source=None):
 rd,wr=os.pipe();ir,iw=os.pipe() if source is None else (source,None)
 src={i:fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,20) for i,fd in ((0,ir),(1,wr),(4,bfd),(5,afd),(6,ofd),(7,pfd)) if fd is not None}
 pid=os.fork()
 if pid==0:
  try:
   for i in (0,1,4,5,6,7):
    if i in src:os.dup2(src[i],i)
    else:
     try:os.close(i)
     except OSError:pass
   for fd in src.values():os.close(fd)
   for fd in (rd,wr,ir,iw):
    if fd is not None and fd not in (0,1,4,5,6,7):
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

class Barrier(AT.AQ.Barrier):
 def __init__(self,exe,args,bfd,afd,ofd,pfd,raw,nr,parent_only=False):
  self.observed=[];self.nr=nr;self.parent_only=parent_only;self.listener=None;self.reaped=False
  c=C.CDLL(None,use_errno=True);F,G=H.AG.AF.AD.Filter,H.AG.AF.AD.Prog
  if nr==1:
   rows=[(0x20,0,0,0),(0x15,0,3,nr),(0x20,0,0,16),(0x15,0,1,1),(6,0,0,0x7fc00000),(6,0,0,0x7fff0000)]
  else:rows=[(0x20,0,0,0),(0x15,0,1,nr),(6,0,0,0x7fc00000),(6,0,0,0x7fff0000)]
  filt=(F*len(rows))(*(F(*x) for x in rows));pr=G(len(rows),filt);a,b=socket.socketpair();a.settimeout(5)
  ir,iw=os.pipe();os.write(iw,raw);os.close(iw);src0=fcntl.fcntl(ir,fcntl.F_DUPFD_CLOEXEC,20);os.close(ir);src6=fcntl.fcntl(ofd,fcntl.F_DUPFD_CLOEXEC,20);src7=fcntl.fcntl(pfd,fcntl.F_DUPFD_CLOEXEC,20);src4=fcntl.fcntl(bfd,fcntl.F_DUPFD_CLOEXEC,20);src5=fcntl.fcntl(afd,fcntl.F_DUPFD_CLOEXEC,20);rd,wr=os.pipe();self.rd=rd
  self.pid=os.fork()
  if self.pid==0:
   try:
    a.close();os.close(rd)
    if c.prctl(38,1,0,0,0):os._exit(111)
    listener=c.syscall(317,1,8,C.byref(pr))
    if listener<0:os._exit(112)
    b.sendmsg([b'L'],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[listener]))]);os.close(listener);b.close()
    os.dup2(src0,0);os.dup2(src6,6);os.dup2(src7,7);os.close(src0);os.close(src6);os.close(src7);os.dup2(wr,1);os.dup2(src4,4);os.dup2(src5,5);os.close(src4);os.close(src5)
    os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name,*args],{})
   except BaseException:os._exit(113)
  b.close();os.close(src0);os.close(src6);os.close(src7);os.close(wr);os.close(src4);os.close(src5)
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
def run(exe,bfd,afd,ofd,pfd,args,st,raw,code=0,name='event',**kw):
 actual,out=observed(exe,[*args,str(st),name],bfd,afd,ofd,pfd,raw,**kw)
 assert actual==code<<8,(actual,code,args,raw[:96].hex(),out)
 assert out==(BA.want(raw,int(st)) if code in (0,10) else b''),(out,code)
 return out
def check(q,raw):
 s=q.stat();assert q.read_bytes()==raw and stat.S_IMODE(s.st_mode)==0o600 and s.st_nlink==1 and s.st_uid==os.geteuid()
def outcome(exe,bfd,afd,ofd,n,tok,st,q,raw,code=0):
 ar=AW.args(n,tok,st,q,raw);seen,receipt=BA.actual(bfd,afd,ofd,ar,10 if code else 0,code)
 p=q.parent.with_name('supervised');p.mkdir(mode=0o700,exist_ok=True);fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
 try:
  result=run(exe,bfd,afd,ofd,fd,ar,seen,receipt,10 if code else 0,q.name);check(p/q.name,receipt)
  BA.inspect(ROOT/'r28ba/fixtures/supervised-resync-inspect.elf',bfd,afd,ofd,ar,seen,(p/q.name).read_bytes(),10 if code else 0)
  return result
 finally:os.close(fd)
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);o=Path(t)/'events';o.mkdir(mode=0o700);ofd=os.open(o,os.O_RDONLY|os.O_DIRECTORY);n='bundle';q=o/'event'
  p=Path(t)/'published';p.mkdir(mode=0o700);pfd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dest=p/'event'
  b=H.expected([(1,0,0)],'summary');AJ.place(d/n,b);AJ.place(a/n,AK.record(d,n,b))
  tok=intent(bfd,afd,d,a,n);hist,packet=produce(bfd,afd,n,tok);AU.publish(publisher,bfd,afd,ofd,n,tok,hist,packet)
  args=AW.args(n,tok,hist,q,packet);st,raw=BA.actual(bfd,afd,ofd,args)
  def v(r=raw,s=st,ar=args,c=0,name='event',**kw):return run(exe,bfd,afd,ofd,pfd,ar,s,r,c,name,**kw)
  def empty():assert not list(p.iterdir()),list(p.iterdir())
  def clear():
   for x in p.iterdir():
    if x.is_dir() and not x.is_symlink():x.rmdir()
    else:x.unlink()
  def barrier(nr=74):return Barrier(exe,[*args,str(st),'event'],bfd,afd,ofd,pfd,raw,nr)
  before=AV.meta(q);v();check(dest,raw);BA.inspect(ROOT/'r28ba/fixtures/supervised-resync-inspect.elf',bfd,afd,ofd,args,st,dest.read_bytes());assert AV.meta(q)==before;clear()
  ok('actual supervised envelope published exact 0600 bytes, independently inspected, source unchanged')
  for i in range(len(raw)):
   r=bytearray(raw);r[i]^=1;v(bytes(r),c=9,preexec=AI.reject(257,trap=True))
  empty();ok('all actual envelope byte corruptions refused before staging')
  for i in range(len(raw)):v(raw[:i],c=9,preexec=AI.reject(257,trap=True))
  for r in (raw+b'x',raw*2,b'x'*1489):v(r,c=9)
  empty();ok('all truncations and trailing bytes refused before staging')
  for off in (0,8,12,16,20,24,28,32,95,96,432):
   v(BA.edit(raw,off,bytes([raw[off]^1])),c=9,preexec=AI.reject(257,trap=True))
  for idx,val in enumerate(('other','0'*64,'2560','other','0'*64,str(int(args[5])^1),str(int(args[6])^1))):
   ar=list(args);ar[idx]=val;v(ar=ar,c=13,preexec=AI.reject(257,trap=True))
  v(s=9,c=13,preexec=AI.reject(257,trap=True));empty()
  ok('rehashed malformed frames and each context mismatch refused before staging')
  for bad in ('','../event','a/b','a'*65,'.','..','-first'):v(c=1,name=bad,preexec=AI.reject(257,trap=True))
  for fd in (None,bfd,afd,ofd):run(exe,bfd,afd,ofd,fd,args,st,raw,1)
  p.chmod(0o770)
  try:v(c=1)
  finally:p.chmod(0o700)
  empty();ok('four distinct safe owner directories and canonical publication basename required')
  for kind in ('file','symlink','fifo','directory'):
   if kind=='file':AJ.place(dest,b'keep')
   elif kind=='symlink':dest.symlink_to('missing')
   elif kind=='fifo':os.mkfifo(dest,0o600)
   else:dest.mkdir(mode=0o700)
   old=dest.lstat();v(c=7,preexec=AI.reject(257,trap=True));assert dest.lstat()==old
   if kind=='file':assert dest.read_bytes()==b'keep'
   clear()
  ok('existing regular, symlink, FIFO and directory refused without replacement')
  for nr in (257,91,17,265):v(c=3,preexec=AI.reject(nr));empty()
  v(c=3,preexec=AI.reject(1,16,2));empty()
  ok('actual anonymous open, chmod, write, pread and link failures leave no name')
  h=barrier()
  try:
   empty();h.next();assert dest.stat().st_size==len(raw);h.next();assert dest.stat().st_size==len(raw)
   h.finish(0,BA.want(raw,st));assert h.observed==[2,2,7],h.observed;check(dest,raw)
  finally:h.close();clear()
  ok('actual three ordered syncs: anonymous inode, linked inode, destination directory')
  for stage in range(3):
   h=barrier()
   try:
    for _ in range(stage):h.next()
    h.fail(3 if stage==0 else 8)
    if stage:check(dest,raw)
    else:empty()
   finally:h.close();clear()
  ok('actual sync faults distinguish prelink failure from postlink uncertainty')
  for stage in range(3):
   h=barrier()
   try:
    for _ in range(stage):h.next()
    h.crash();assert os.read(h.rd,65536)==b''
    if stage:check(dest,raw);v(c=7)
    else:empty()
   finally:h.close();clear()
  ok('actual SIGKILL at each sync boundary preserves linked evidence without success')
  h=barrier(265)
  try:
   AJ.place(dest,b'competitor');old=dest.stat();h.finish(7,b'');AJ.same(dest,b'competitor',old)
  finally:h.close();clear()
  ok('actual racing name creation preserved; atomic link cannot replace')
  for stage in (1,2):
   for mutation in ('bytes','samebytes','mode','mtime','atime','hardlink','symlink','missing'):
    h=barrier()
    try:
     for _ in range(stage):h.next()
     if mutation=='bytes':dest.write_bytes(bytes([raw[0]^1])+raw[1:])
     elif mutation=='samebytes':dest.rename(p/'old');AJ.place(dest,raw)
     elif mutation=='mode':dest.chmod(0o640)
     elif mutation=='mtime':s=dest.stat();os.utime(dest,ns=(s.st_atime_ns,s.st_mtime_ns+1000000))
     elif mutation=='atime':s=dest.stat();os.utime(dest,ns=(s.st_atime_ns+1000000,s.st_mtime_ns))
     elif mutation=='hardlink':os.link(dest,p/'other')
     elif mutation=='symlink':dest.rename(p/'old');dest.symlink_to('old')
     else:dest.unlink()
     h.finish(8,b'')
    finally:h.close();clear()
  ok('all eight postlink byte, metadata and namespace mutations at both barriers uncertain')
  for directory in (d,a,o,p):
   for stage in (0,1,2):
    h=barrier()
    try:
     for _ in range(stage):h.next()
     directory.chmod(0o770);h.finish(3 if stage==0 else 8,b'')
     if stage:assert dest.exists()
     else:empty()
    finally:h.close();directory.chmod(0o700);clear()
  ok('all four authority mutations at all three sync barriers fail closed')
  h=barrier(74);moved=p.with_name('moved')
  try:
   p.rename(moved);p.mkdir(mode=0o700);h.finish(0,BA.want(raw,st));assert not list(p.iterdir());check(moved/'event',raw)
  finally:h.close();p.rmdir();moved.rename(p);clear()
  ok('held destination pathname rename publishes only to original directory identity')
  v(c=14,preexec=AI.reject(1,16,1));check(dest,raw);v(c=7);clear()
  ok('post-publication report failure distinct; existing evidence retained')
  # Blocking regular input works; nonblocking input fails before staging.
  with tempfile.TemporaryFile() as f:
   f.write(raw);f.seek(0);v(source=f.fileno());check(dest,raw);clear()
   f.seek(0);flags=fcntl.fcntl(f,fcntl.F_GETFL)|os.O_NONBLOCK;fcntl.fcntl(f,fcntl.F_SETFL,flags);v(c=1,source=f.fileno());empty()
   assert fcntl.fcntl(f,fcntl.F_GETFL)==flags
  ok('blocking regular source accepted; nonblocking source refused without flag modification')
  h=barrier(60)
  try:
   assert os.read(h.rd,65536)==BA.want(raw,st);h.crash();check(dest,raw);v(c=7)
  finally:h.close();clear()
  ok('complete report followed by actual SIGKILL is not normal publication exit')
  for status,ph in [(3,AT.AQ.ZERO),(9,AT.AQ.ZERO),(12,AT.AQ.ZERO),(13,AT.AQ.ZERO),(8,(1,4,4,4,0))]:
   pkt=AT.AS.expected(bfd,afd,n,tok,status,ph);q.unlink();AU.publish(publisher,bfd,afd,ofd,n,tok,2560,pkt,code=10);ar=AW.args(n,tok,2560,q,pkt);s,r=BA.actual(bfd,afd,ofd,ar,10,10);v(r,s,ar,10);check(dest,r);clear()
  ok('all five actual supervised historical non-success envelopes published with exit 10')
  ar=['a'*64,'f'*64,'65535','b'*64,'f'*64,str(2**64-1),str(2**64-1)];s,r=BA.actual(bfd,afd,ofd,ar,10,7);v(r,s,ar,10,'z'*64);check(p/('z'*64),r);clear()
  ok('maximum publication name and context widths supported')
  (d/n).unlink();(a/n).unlink();q.unlink();v(preexec=AI.reject(57,trap=True));check(dest,raw);clear()
  for nr in (263,82,73,322):v(preexec=AI.reject(nr,trap=True));check(dest,raw);clear()
  ok('no target recovery, subprocess, unlink, rename or lock; historical publication only')
  os.close(bfd);os.close(afd);os.close(ofd);os.close(pfd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
