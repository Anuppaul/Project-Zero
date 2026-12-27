"""External exact desktop session oracle and native fault probes."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,fcntl,contextlib,tempfile,resource,importlib.util,json,signal,time,socket,subprocess as sp,select,struct,ctypes as C,array,threading
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('bh',ROOT/'r28bh/test.py')
BH=importlib.util.module_from_spec(spec);spec.loader.exec_module(BH)
BF,BD,H,P,AI,AJ,AK,AN,BB=BH.BF,BH.BD,BH.H,BH.P,BH.AI,BH.AJ,BH.AK,BH.AN,BH.BB
D,E=AK.D,AK.E
PIN=(*BH.PIN,ROOT/'r28bh/fixtures/intent-dispatch.elf')
@contextlib.contextmanager
def granted(targets):
 copies={k:fcntl.fcntl(v,fcntl.F_DUPFD_CLOEXEC,40) for k,v in targets.items() if v is not None}
 backups={}
 try:
  for k in targets:
   try:backups[k]=(fcntl.fcntl(k,fcntl.F_DUPFD_CLOEXEC,40),fcntl.fcntl(k,fcntl.F_GETFD))
   except OSError:backups[k]=None
  for k in targets:
   if k in copies:os.dup2(copies[k],k)
   else:
    try:os.close(k)
    except OSError:pass
  yield tuple(copies)
 finally:
  for k,b in backups.items():
   if b is not None:os.dup2(b[0],k);fcntl.fcntl(k,fcntl.F_SETFD,b[1]);os.close(b[0])
   else:
    try:os.close(k)
    except OSError:pass
  for f in copies.values():os.close(f)
def spawn(exe,args,fds,images,cookie=b'',display=None,preexec=None,extra=()):
 a,b=socket.socketpair() if display is None else (None,display)
 if a:a.settimeout(8)
 targets=dict(zip(range(3,11),(b.fileno(),*fds,*images)))
 try:
  with granted(targets) as inherited:
   p=sp.Popen(['chroot',str(exe.parent),'/'+exe.name,*args],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(*inherited,*extra),preexec_fn=preexec)
 finally:
  if display is None:b.close()
 if cookie is not None:
  try:p.stdin.write(cookie);p.stdin.close()
  except BrokenPipeError:pass
  p.stdin=None
 return p,a
def finish(p,code,fault=None):
 if fault:fault.drain(p)
 out,err=p.communicate(timeout=12)
 assert (p.returncode,err)==(code,b''),(p.returncode,code,out,err)
 if code not in (0,10):assert not out,(code,out)
 return out
def check(fds,d,a,events,pub,args,out,rows,initial=0,workflow=0,historical=0,phase=None):
 mode,n,first,second,seconds=args
 raw,proof=AK.validate(d,a,n,rows,mode)
 tok=BB.AO.token(d,a,n)
 result=json.loads(out)
 assert set(result)=={'publisher_exit','workflow_exit','workflow'} and result['publisher_exit']==initial and result['workflow_exit']==workflow
 payload=json.dumps(result['workflow'],separators=(',',':')).encode()+b'\n'
 assert out==b'{"publisher_exit":'+str(initial).encode()+b',"workflow_exit":'+str(workflow).encode()+b',"workflow":'+payload[:-1]+b'}\n'
 BH.verify(fds,[n,tok,first,second,seconds],events,pub,payload,workflow,historical,phase)
 assert (d/n).read_bytes()==raw and (a/n).read_bytes()==proof
class Fault:
 """Real syscall notification; reject first matching fsync, allow later retries."""
 def __init__(self,nr=74,arg=4,reject=(0,),scope=None):
  a,b=socket.socketpair();self.a=socket.socket(fileno=fcntl.fcntl(a.fileno(),fcntl.F_DUPFD_CLOEXEC,100));self.b=socket.socket(fileno=fcntl.fcntl(b.fileno(),fcntl.F_DUPFD_CLOEXEC,100));a.close();b.close();self.a.settimeout(5);self.listener=None;self.count=0;self.reject=reject;self.scope=scope
  F,G=H.AG.AF.AD.Filter,H.AG.AF.AD.Prog
  rows=[(0x20,0,0,0),(0x15,0,3,nr),(0x20,0,0,16),(0x15,0,1,arg),(6,0,0,0x7fc00000),(6,0,0,0x7fff0000)] if arg is not None else [(0x20,0,0,0),(0x15,0,1,nr),(6,0,0,0x7fc00000),(6,0,0,0x7fff0000)]
  self.buf=(F*len(rows))(*(F(*x) for x in rows));self.pr=G(len(rows),self.buf)
 def setup(self):
  self.a.close();c=C.CDLL(None,use_errno=True)
  if c.prctl(38,1,0,0,0):os._exit(111)
  listener=c.syscall(317,1,8,C.byref(self.pr))
  if listener<0:os._exit(112)
  self.b.sendmsg([b'L'],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[listener]))]);os.close(listener);self.b.close()
 def attach(self):
  self.b.close();msg,anc,_,_=self.a.recvmsg(1,socket.CMSG_SPACE(4));assert msg==b'L'
  for level,typ,data in anc:
   if level==socket.SOL_SOCKET and typ==socket.SCM_RIGHTS:self.listener=struct.unpack('i',data[:4])[0]
  assert self.listener is not None
 def drain(self,p):
  deadline=time.monotonic()+12
  while time.monotonic()<deadline:
   if p.poll() is not None:assert self.count>max(self.reject);return
   if not select.select([self.listener],[],[],.05)[0]:continue
   req=bytearray(80)
   try:fcntl.ioctl(self.listener,0xc0502100,req,True)
   except FileNotFoundError:continue
   id,tid=struct.unpack_from('<QI',req)
   match=True
   if self.scope=='parent':match=tid==p.pid
   elif self.scope=='direct':
    try:
     status=Path(f'/proc/{tid}/status').read_text()
     match=int(next(x.split()[1] for x in status.splitlines() if x.startswith('PPid:')))==p.pid
    except FileNotFoundError:match=False
   deny=match and self.count in self.reject
   response=struct.pack('<QqiI',id,0,-5 if deny else 0,0 if deny else 1)
   self.count+=int(match)
   try:fcntl.ioctl(self.listener,0xc0182101,response)
   except FileNotFoundError:pass
  raise AssertionError('fault timeout')
 def close(self):
  self.a.close();self.b.close()
  if self.listener is not None:os.close(self.listener)
def synthetic(s):
 D.setup(s);E.action(s,435,94,b'Export writes');E.action(s);D.wm(s)
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);d,a,fd,afd=AK.dirs(tmp);events=t/'events';pub=t/'published'
  for q in (events,pub):q.mkdir(mode=0o700)
  ofd,pfd=[os.open(q,os.O_RDONLY|os.O_DIRECTORY) for q in (events,pub)]
  fds=(fd,afd,ofd,pfd);images=tuple(os.open(q,os.O_RDONLY|os.O_NOATIME) for q in PIN)
  args=['summary','bundle','event','final','10']
  def clear():
   for q in (d,a,events,pub):
    for x in q.iterdir():x.unlink()
  def empty():assert not any(list(q.iterdir()) for q in (d,a,events,pub))
  def call(code=0,ar=args,im=images,ff=fds,interact=False,fault=None,**kw):
   p,s=spawn(exe,ar,ff,im,preexec=fault.setup if fault else kw.pop('preexec',None),extra=(fault.b.fileno(),) if fault else (),**kw)
   try:
    if fault:fault.attach()
    if interact:synthetic(s)
    return finish(p,code,fault)
   finally:P.cleanup(p,s)
  try:
   for mode in ('summary','profile'):
    ar=[mode,*args[1:]];out=call(ar=ar,interact=True);check(fds,d,a,events,pub,ar,out,[(1,0,0)]);clear()
   ok('native GUI publication through named planner and both evidence tiers, summary and profile')
   ar=['profile','a'*64,'b'*64,'c'*64,'10'];p,s=spawn(exe,ar,fds,images)
   try:
    D.setup(s);D.wm(s);out=finish(p,0);check(fds,d,a,events,pub,ar,out,[]);clear()
   finally:P.cleanup(p,s)
   ok('maximum canonical names and actual zero-row capture through full native session')

   for ar in ([],['wrong',*args[1:]],['s',*args[1:]],['summary','../x',*args[2:]],['summary','bundle','-x','final','10'],['summary','bundle','event','final','01']):
    call(1,ar);empty()
   for ff in ((fd,afd,ofd,None),(fd,afd,ofd,ofd),(fd,fd,ofd,pfd)):call(1,ff=ff)
   ok('canonical selector, names, deadline and four distinct authorities required')
   for i,pin in enumerate(PIN):
    data=pin.read_bytes()
    for v in (data[:-1],data+b'x',b'X'+data[1:],data[:-1]+b'X'):
     with tempfile.TemporaryFile() as f:
      f.write(v);f.flush();ro=os.open(f'/proc/self/fd/{f.fileno()}',os.O_RDONLY)
      try:
       im=list(images);im[i]=ro;call(9,im=im,preexec=AI.reject(57,trap=True));empty()
      finally:os.close(ro)
    im=list(images);im[i]=None;call(1,im=im,preexec=AI.reject(57,trap=True));empty()
   ok('all three exact image pins, truncations, corruptions and missing descriptors refused before GUI')
   for f in images:os.lseek(f,33,os.SEEK_SET)
   out=call(interact=True);check(fds,d,a,events,pub,args,out,[(1,0,0)])
   assert all(os.lseek(f,0,os.SEEK_CUR)==33 for f in images);clear()
   ok('all three source OFD offsets preserved')
   fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   try:call(5);empty()
   finally:fcntl.flock(fd,fcntl.LOCK_UN)
   AJ.place(a/'bundle',b'keep');call(5);assert (a/'bundle').read_bytes()==b'keep' and not list(d.iterdir());clear()
   ok('busy lease and existing independent journal prevent GUI dispatch')
   for nr in (319,293,57,436,228):call(3,preexec=AI.reject(nr));empty()
   ok('memfd, pipe, fork, close and clock failures suppress session')
   call(5,preexec=AI.reject(322));empty()
   ok('actual sealed publisher exec failure prevents intent dispatch')
   for nr,arg,expected in ((74,5,5),(265,4,5)):
    # Fault at journal sync leaves journal only; no GUI recovery dispatch.
    # linkat destination dirfd is argument 2 (offset 32); use static rejection for that case.
    kw={'preexec':AI.reject(nr,16 if nr==74 else 32,arg)}
    call(expected,interact=True,**kw)
    assert (a/'bundle').exists() and not (d/'bundle').exists() and not list(events.iterdir()) and not list(pub.iterdir());clear()
   ok('actual journal-only failure and bundle-link refusal retain evidence without dispatch')
   fault=Fault()
   try:
    out=call(10,interact=True,fault=fault);check(fds,d,a,events,pub,args,out,[(1,0,0)],initial=8);clear()
   finally:fault.close()
   ok('actual publisher post-link sync fault followed by successful recovery remains explicit non-success')
   for denied,initial in (((1,),0),((0,1),8)):
    fault=Fault(reject=denied)
    try:
     out=call(10,interact=True,fault=fault)
     check(fds,d,a,events,pub,args,out,[(1,0,0)],initial=initial,workflow=10,historical=8,phase=(1,4,3,3,0));clear()
    finally:fault.close()
   ok('actual recovery sync fault retains workflow non-success for both publisher status values')
   call(5,cookie=b'x');empty()
   ok('malformed cookie framing refuses GUI session without evidence')

   # Parent closes cookie/display after fork; the server observes EOF after GUI finishes.
   for i,pin in enumerate(PIN):
    with tempfile.TemporaryFile() as f:
     f.write(pin.read_bytes());f.flush();ro=os.open(f'/proc/self/fd/{f.fileno()}',os.O_RDONLY)
     im=list(images);im[i]=ro
     try:p,s=spawn(exe,args,fds,im)
     finally:os.close(ro)
     try:
      D.setup(s);os.pwrite(f.fileno(),b'BAD!',0)
      E.action(s,435,94,b'Export writes');E.action(s);D.wm(s)
      out=finish(p,0 if i==2 else 8)
      if i==2:check(fds,d,a,events,pub,args,out,[(1,0,0)])
      else:assert (d/'bundle').exists() and (a/'bundle').exists() and not list(events.iterdir()) and not list(pub.iterdir())
      clear()
     finally:P.cleanup(p,s)
   ok('BH private sealed image survives source mutation; BF/BG re-admission refuses modified sources')
   for q in (events/'event',pub/'final'):
    AJ.place(q,b'keep');call(8,interact=True);assert q.read_bytes()==b'keep' and (d/'bundle').exists();clear()
   ok('existing evidence cannot be overwritten even after GUI publication')
   for nr,scope,denied,code in ((322,'direct',(1,),8),(275,'parent',(0,),14)):
    fault=Fault(nr,None,denied,scope);p,s=spawn(exe,args,fds,images,preexec=fault.setup,extra=(fault.b.fileno(),))
    failures=[]
    def handle():
     try:fault.drain(p)
     except BaseException as ex:failures.append(ex)
    try:
     fault.attach();thread=threading.Thread(target=handle);thread.start()
     synthetic(s);out=finish(p,code);thread.join(13)
     assert not thread.is_alive() and not failures,(failures,fault.count)
     assert (d/'bundle').exists() and (a/'bundle').exists()
     assert bool(list(events.iterdir()))==(code==14) and bool(list(pub.iterdir()))==(code==14)
     clear()
    finally:P.cleanup(p,s);fault.close()
   ok('actual dispatcher exec denial and outer report transport failure preserve only completed evidence')

   for sig,code in ((signal.SIGINT,130),(signal.SIGTERM,143)):
    p,s=spawn(exe,args,fds,images)
    try:D.setup(s);p.send_signal(sig);finish(p,code);empty()
    finally:P.cleanup(p,s)
   p,s=spawn(exe,[*args[:-1],'1'],fds,images)
   try:D.setup(s);finish(p,4);empty()
   finally:P.cleanup(p,s)
   ok('actual cancellation and monotonic deadline during interactive GUI prevent handoff')
   p,s=spawn(exe,args,fds,images)
   try:
    D.setup(s);p.kill();out,err=p.communicate(timeout=5)
    assert p.returncode==-signal.SIGKILL and not out and not err
    while s.recv(4096):pass
    empty()
   finally:P.cleanup(p,s)
   ok('actual supervisor SIGKILL during GUI closes display and yields no completion')

  finally:
   for f in (*fds,*images):os.close(f)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
