"""External exact dual-authority publication/recovery oracle."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,tempfile,stat,subprocess as sp,fcntl,socket,importlib.util,signal,resource,ctypes as C,array,select
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('resync_oracle',ROOT/'r28aj/test.py')
AJ=importlib.util.module_from_spec(spec);spec.loader.exec_module(AJ)
AI,H,P,D,E=AJ.AI,AJ.H,AJ.P,AJ.D,AJ.E
def spawn(exe,args,bfd,afd,cookie=b'',display=None,preexec=None):
 a,b=socket.socketpair() if display is None else (None,display)
 if a:a.settimeout(10)
 targets={3:b.fileno(),4:bfd,5:afd};targets={k:v for k,v in targets.items() if v is not None}
 sources={k:fcntl.fcntl(v,fcntl.F_DUPFD_CLOEXEC,20) for k,v in targets.items()};backup={}
 for k in (3,4,5):
  try:backup[k]=fcntl.fcntl(k,fcntl.F_DUPFD_CLOEXEC,20)
  except OSError:backup[k]=None
 try:
  for k in (3,4,5):
   if k in sources:os.dup2(sources[k],k)
   else:
    try:os.close(k)
    except OSError:pass
  p=sp.Popen(['chroot',str(exe.parent),'/'+exe.name,*args],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple(targets),preexec_fn=preexec)
 finally:
  for k,v in backup.items():
   if v is not None:os.dup2(v,k);os.close(v)
   elif k in targets:os.close(k)
  for v in sources.values():os.close(v)
  if display is None:b.close()
 if cookie is not None:
  try:p.stdin.write(cookie);p.stdin.close()
  except BrokenPipeError:pass
  p.stdin=None
 return p,a
def launch(exe,bfd,afd,mode='summary',name='bundle',**kw):
 return spawn(exe,[mode,'80',name],bfd,afd,**kw)
def recover(exe,bfd,afd,name='bundle',code=0,**kw):
 p,a=spawn(exe,[name],bfd,afd,**kw)
 try:P.finish(p,code);assert a.recv(1)==b''
 finally:P.cleanup(p,a)
def record(d,name,b):
 st=d.stat();n=name.encode();return struct.pack('<8sIIQQII64s128s',b'PZWAUT01',1,0,st.st_dev,st.st_ino,len(n),0,n,b[-128:])
def validate(d,a,name,rows,mode):
 b=H.expected(rows,mode);q=d/name;r=a/name
 assert q.read_bytes()==b and r.read_bytes()==record(d,name,b)
 for v in (q,r):assert stat.S_IMODE(v.stat().st_mode)==0o600 and v.stat().st_nlink==1
 return b,r.read_bytes()
def dirs(t):
 d=Path(t)/'bundles';a=Path(t)/'authority';d.mkdir(mode=0o700);a.mkdir(mode=0o700)
 return d,a,os.open(d,os.O_RDONLY|os.O_DIRECTORY),os.open(a,os.O_RDONLY|os.O_DIRECTORY)
def workflow(pub,rec,mode,case):
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=dirs(t);p=s=None;q=d/'bundle';r=a/'bundle'
  try:
   if case=='same directory':
    p,s=launch(pub,bfd,bfd,mode);P.finish(p,1);recover(rec,bfd,bfd,code=1);P.nofile(d);P.nofile(a);return
   if case=='missing authority':
    p,s=launch(pub,bfd,None,mode);P.finish(p,1);recover(rec,bfd,None,code=1);P.nofile(d);P.nofile(a);return
   if case=='group writable authority':
    a.chmod(0o770);p,s=launch(pub,bfd,afd,mode);P.finish(p,1);recover(rec,bfd,afd,code=1);P.nofile(d);P.nofile(a);return
   if case in ('existing bundle','existing authority'):
    dest=q if case=='existing bundle' else r;AJ.place(dest,b'keep');before=dest.stat()
    p,s=launch(pub,bfd,afd,mode);P.finish(p,7);AJ.same(dest,b'keep',before);P.nofile(a if dest==q else d);return
   faults={'authority link denial':(265,32,5,False,3,False,False),'authority sync denial':(74,16,5,False,10,True,False),'bundle link denial':(265,32,4,False,11,True,False),'bundle sync denial':(74,16,4,False,8,True,True),'authority link crash':(265,32,5,True,-signal.SIGSYS,False,False),'authority sync crash':(74,16,5,True,-signal.SIGSYS,True,False),'bundle link crash':(265,32,4,True,-signal.SIGSYS,True,False),'bundle sync crash':(74,16,4,True,-signal.SIGSYS,True,True)}
   fault=faults.get(case);kw={'preexec':AI.reject(*fault[:4])} if fault else {}
   p,s=launch(pub,bfd,afd,mode,**kw);D.setup(s);P.nofile(d);P.nofile(a);rows=[]
   if case in ('max','overflow'):
    seq=11
    def req():
     nonlocal seq
     while True:
      v=E.P.req(s);seq=(seq+1)&65535
      if v[0]!=43:return v
      s.sendall(E.P.reply(seq))
    for i in range(3121 if case=='overflow' else 3120):
     E.click(s)
     try:
      assert req()[0]==61;xs=[req() for _ in range(27)]
      if i<3120:assert b'Exported CSV row.' in xs[-1]
     except (ConnectionError,AssertionError):
      if case!='overflow' or i!=3120:raise
    if case=='overflow':P.finish(p,2);P.nofile(d);P.nofile(a);return
    rows=[(0,0,0)]*3120
   elif case!='empty':
    E.action(s,435,94,b'Export writes');E.action(s);rows=[(1,0,0)];P.nofile(d);P.nofile(a)
   if case=='late authority conflict':AJ.place(r,b'competing')
   if case=='late bundle conflict':AJ.place(q,b'competing')
   D.wm(s);P.finish(p,fault[4] if fault else {'late authority conflict':7,'late bundle conflict':11}.get(case,0))
   if case=='late authority conflict':assert r.read_bytes()==b'competing';P.nofile(d);return
   if case=='late bundle conflict':assert q.read_bytes()==b'competing' and r.read_bytes()==record(d,q.name,H.expected(rows,mode));recover(rec,bfd,afd,code=9);return
   if fault:
    b=H.expected(rows,mode)
    if fault[5]:assert r.read_bytes()==record(d,q.name,b)
    else:P.nofile(a)
    if not fault[6]:P.nofile(d);recover(rec,bfd,afd,code=9);return
   b,proof=validate(d,a,q.name,rows,mode);bs=q.stat();rs=r.stat()
   recover(rec,bfd,afd);recover(rec,bfd,afd);AJ.same(q,b,bs);AJ.same(r,proof,rs)
  finally:P.cleanup(p,s);os.close(bfd);os.close(afd)
def attack(rec,kind):
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=dirs(t);q=d/'bundle';r=a/'bundle';b=H.expected([(1,0,0)],'summary');proof=record(d,q.name,b)
  AJ.place(q,b);AJ.place(r,proof)
  try:
   if kind=='missing proof':r.unlink()
   elif kind=='wrong proof':AJ.place(r,record(d,q.name,H.expected([(9,0,0)],'summary')))
   elif kind=='valid substituted bundle':AJ.place(q,H.expected([(9,0,0)],'summary'))
   elif kind=='symlink proof':r.unlink();r.symlink_to('missing')
   elif kind=='hardlink proof':os.link(r,a/'other')
   elif kind=='wrong mode proof':r.chmod(0o644)
   elif kind=='fifo proof':r.unlink();os.mkfifo(r,0o600)
   elif kind=='wrong directory binding':AJ.place(r,record(a,q.name,b))
   elif kind=='wrong name binding':AJ.place(r,record(d,'other',b))
   elif kind=='trailing proof':AJ.place(r,proof+b'X')
   elif kind=='truncated proof':AJ.place(r,proof[:-1])
   elif kind=='bundle directory rename':
    d.rename(d.with_name('moved'));d=d.with_name('moved');q=d/q.name
    recover(rec,bfd,afd);assert q.read_bytes()==b;return
   else:raise AssertionError(kind)
   before=q.stat();actual=q.read_bytes();recover(rec,bfd,afd,code=9);AJ.same(q,actual,before)
  finally:os.close(bfd);os.close(afd)
def concurrent(pub,rec):
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=dirs(t);p=q=x=y=None
  try:
   p,x=launch(pub,bfd,afd);D.setup(x);q,y=launch(pub,bfd,afd);D.setup(y)
   E.action(x);E.action(y,435,94,b'Export writes');E.action(y);P.nofile(d);P.nofile(a)
   D.wm(x);D.wm(y);codes=[p.wait(timeout=10),q.wait(timeout=10)]
   assert sorted(codes)==[0,7],codes
   P.finish(p,codes[0]);P.finish(q,codes[1]);validate(d,a,'bundle',[(0,0,0)] if codes[0]==0 else [(1,0,0)],'summary')
   assert len(list(d.iterdir()))==len(list(a.iterdir()))==1;recover(rec,bfd,afd)
  finally:P.cleanup(p,x);P.cleanup(q,y);os.close(bfd);os.close(afd)
def traced(exe,bfd,afd,name,mutate):
 # Real kernel seccomp user notification stops the last fsync before
 # execution, permitting a deterministic external race without ptrace.
 c=C.CDLL(None,use_errno=True)
 F,G=H.AG.AF.AD.Filter,H.AG.AF.AD.Prog
 filters=(F*4)(F(0x20,0,0,0),F(0x15,0,1,74),F(6,0,0,0x7fc00000),F(6,0,0,0x7fff0000))
 pr=G(4,filters);a,b=socket.socketpair();a.settimeout(5)
 src4=fcntl.fcntl(bfd,fcntl.F_DUPFD_CLOEXEC,20);src5=fcntl.fcntl(afd,fcntl.F_DUPFD_CLOEXEC,20)
 pid=os.fork()
 if pid==0:
  try:
   a.close()
   if c.prctl(38,1,0,0,0):os._exit(111)
   listener=c.syscall(317,1,8,C.byref(pr))
   if listener<0:os._exit(112)
   b.sendmsg([b'L'],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[listener]))]);os.close(listener);b.close()
   os.dup2(src4,4);os.dup2(src5,5);os.close(src4);os.close(src5)
   os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name,name],{})
  except BaseException:os._exit(113)
 listener=None;b.close();os.close(src4);os.close(src5)
 try:
  msg,anc,_,_=a.recvmsg(1,socket.CMSG_SPACE(4));assert msg==b'L'
  for level,typ,data in anc:
   if level==socket.SOL_SOCKET and typ==socket.SCM_RIGHTS:listener=struct.unpack('i',data[:4])[0]
  assert listener is not None
  for count in range(4):
   assert select.select([listener],[],[],5)[0]
   req=bytearray(80);fcntl.ioctl(listener,0xc0502100,req,True)
   id,tid,flags,nr,arch,ip,arg=struct.unpack_from('<QIIiIQQ',req)
   assert nr==74 and arg==(0,5,1,4)[count],(nr,arg)
   if count==3:mutate()
   fcntl.ioctl(listener,0xc0182101,struct.pack('<QqiI',id,0,0,1))
  _,st=os.waitpid(pid,0);assert os.WIFEXITED(st) and os.WEXITSTATUS(st)==8,st
 finally:
  a.close()
  if listener is not None:os.close(listener)
  try:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
  except ProcessLookupError:pass
def main(pub,rec,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=[]
 def ok(n):out.append(n);print(n,flush=True)
 for mode in ('summary','profile'):
  for case in ('normal','empty','max','overflow','bundle sync denial'):
   workflow(pub,rec,mode,case);ok(mode+' '+case+' exact dual-authority disposition')
 for case in ('same directory','missing authority','group writable authority','existing bundle','existing authority','late authority conflict','late bundle conflict','authority link denial','authority sync denial','bundle link denial','authority link crash','authority sync crash','bundle link crash','bundle sync crash'):
  workflow(pub,rec,'summary',case);ok(case+' exact dual-authority disposition')
 concurrent(pub,rec);ok('concurrent publishers exactly one journal and bundle winner')
 for kind in ('missing proof','wrong proof','valid substituted bundle','symlink proof','hardlink proof','wrong mode proof','fifo proof','wrong directory binding','wrong name binding','trailing proof','truncated proof','bundle directory rename'):
  attack(rec,kind);ok(kind+' exact recovery disposition')
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=dirs(t);q=d/'bundle';r=a/'bundle';b=H.expected([(1,0,0)],'summary');proof=record(d,q.name,b)
  try:
   AJ.place(q,b);bs=q.stat()
   for i in range(len(proof)):
    mutated=proof[:i]+bytes([proof[i]^128])+proof[i+1:];AJ.place(r,mutated);rs=r.stat();recover(rec,bfd,afd,code=9);AJ.same(r,mutated,rs);AJ.same(q,b,bs)
   ok('every authority record byte independently corrupted and rejected')
   AJ.place(r,proof);rs=r.stat()
   for fd in (5,4):
    recover(rec,bfd,afd,code=8,preexec=AI.reject(74,16,fd));AJ.same(q,b,bs);AJ.same(r,proof,rs)
    recover(rec,bfd,afd);AJ.same(q,b,bs);AJ.same(r,proof,rs);ok('recovery sync failure directory '+str(fd)+' exact repeat recovery')
   for kind in ('authority replacement','authority content mutation'):
    AJ.place(r,proof)
    def mutate():
     if kind=='authority replacement':r.rename(a/'old');AJ.place(r,proof)
     else:AJ.place(r,proof[:-1]+bytes([proof[-1]^1]))
    traced(rec,bfd,afd,q.name,mutate);AJ.same(q,b,bs)
    if kind=='authority replacement':assert (a/'old').read_bytes()==r.read_bytes()==proof;(a/'old').unlink()
    else:assert r.read_bytes()!=proof
    ok('actual post-sync '+kind+' rejected')
  finally:os.close(bfd);os.close(afd)
 report.write_text('\n'.join(out)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
