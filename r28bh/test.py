"""External test oracle; no host interpreter used by runtime."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,fcntl,contextlib,tempfile,resource,importlib.util,json,signal,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('bg',ROOT/'r28bg/test.py')
BG=importlib.util.module_from_spec(spec);spec.loader.exec_module(BG)
BF,BD,H,P,AI,AJ,AK,AN,BB=BG.BF,BG.BD,BG.H,BG.P,BG.AI,BG.AJ,BG.AK,BG.AN,BG.BB
verify=BG.verify
PIN=(BG.PIN,ROOT/'r28bg/fixtures/recovery-workflow.elf')
@contextlib.contextmanager
def borrowed(fds,images):
 copies=[fcntl.fcntl(f,fcntl.F_DUPFD_CLOEXEC,30) if f is not None else None for f in (*fds,*images)]
 backups=[]
 try:
  for i in (8,9):
   try:backups.append((i,fcntl.fcntl(i,fcntl.F_DUPFD_CLOEXEC,30),fcntl.fcntl(i,fcntl.F_GETFD)))
   except OSError:backups.append((i,None,None))
  for i,src in zip((8,9),copies[4:]):
   if src is not None:os.dup2(src,i)
   else:
    try:os.close(i)
    except OSError:pass
  yield copies[:4]
 finally:
  for i,b,flags in backups:
   if b is not None:os.dup2(b,i);fcntl.fcntl(i,fcntl.F_SETFD,flags);os.close(b)
   else:
    try:os.close(i)
    except OSError:pass
  for f in copies:
   if f is not None:os.close(f)
def output(exe,fds,images,args,code=0,**kw):
 with borrowed(fds,images) as ff:st,out=BB.observed(exe,args,*ff,**kw)
 assert st==code<<8,(st,code,args,out)
 if code not in (0,10):assert not out,(code,out)
 return out
def gate(exe,fds,images,args,nr,parent_only=False):
 with borrowed(fds,images) as ff:return BF.Gate(exe,args,*ff,b'',nr,parent_only)
def next_dispatch(h):
 for _ in range(1024):
  h.next()
  status=Path(f'/proc/{h.tid}/status').read_text()
  if int(next(x.split()[1] for x in status.splitlines() if x.startswith('PPid:')))==h.pid:return
 raise AssertionError('dispatch not observed')
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);d,a,fd,afd=AK.dirs(tmp)
  events=t/'events';pub=t/'published'
  for q in (events,pub):q.mkdir(mode=0o700)
  ofd,pfd=[os.open(q,os.O_RDONLY|os.O_DIRECTORY) for q in (events,pub)]
  fds=(fd,afd,ofd,pfd);images=tuple(os.open(q,os.O_RDONLY|os.O_NOATIME) for q in PIN)
  n='bundle';raw=H.expected([(1,0,0)],'summary')
  def pair(name):AJ.place(d/name,raw);AJ.place(a/name,AK.record(d,name,raw))
  pair(n);pair('other');args=[n,'event','final','10']
  tok=BB.AO.token(d,a,n);oracle=[n,tok,*args[1:]]
  def invoke(code=0,ar=args,im=images,ff=fds,**kw):return output(exe,ff,im,ar,code,**kw)
  def clear():
   for q in [*events.iterdir(),*pub.iterdir()]:q.unlink()
  def empty():assert not list(events.iterdir()) and not list(pub.iterdir())
  try:
   out=invoke();verify(fds,oracle,events,pub,out);clear()
   ok('actual planner selects named eligible row among multiple eligible rows; exact independent two-tier oracle')
   for name in ('missing','zmissing'):invoke(7,[name,*args[1:]]);empty()
   AJ.place(d/'orphan',raw);AJ.place(a/'journal',AK.record(d,'journal',raw));AJ.place(d/'invalid',b'x')
   for name in ('orphan','journal','invalid'):invoke(7,[name,*args[1:]]);empty()
   ok('missing, orphan bundle, journal-only and invalid selected rows refuse dispatch')
   for ar in ([],['../x',*args[1:]],['bundle','../x','final','10'],['bundle','event','-x','10'],['bundle','event','final','01']):
    invoke(1,ar);empty()
   for ff in ((fd,afd,ofd,None),(fd,afd,ofd,ofd)):invoke(1,ff=ff)
   ok('canonical explicit selection, publication names, deadline and distinct authorities required')
   for i,pin in enumerate(PIN):
    for data in (pin.read_bytes()[:-1],b'X'+pin.read_bytes()[1:],pin.read_bytes()[:-1]+b'X'):
     with tempfile.TemporaryFile() as f:
      f.write(data);f.flush();ro=os.open(f'/proc/self/fd/{f.fileno()}',os.O_RDONLY)
      try:
       im=list(images);im[i]=ro;invoke(9,im=im,preexec=AI.reject(57,trap=True))
      finally:os.close(ro)
    im=list(images);im[i]=None;invoke(1,im=im,preexec=AI.reject(57,trap=True))
   empty();ok('both supplied image pins and missing descriptor refuse before child launch')
   for f in images:os.lseek(f,17,os.SEEK_SET)
   out=invoke();verify(fds,oracle,events,pub,out);clear()
   assert all(os.lseek(f,0,os.SEEK_CUR)==17 for f in images)
   ok('both supplied image offsets preserved')
   fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   try:invoke(5);empty()
   finally:fcntl.flock(fd,fcntl.LOCK_UN)
   ok('actual planner busy exit forbids workflow dispatch')
   for nr in (319,293,57,436,228):invoke(3,preexec=AI.reject(nr));empty()
   ok('native allocation, pipe, fork, close and clock faults suppress dispatch')
   h=gate(exe,fds,images,args,322)
   try:h.fail(5);empty()
   finally:h.close()
   h=gate(exe,fds,images,args,322)
   try:next_dispatch(h);h.fail(8);empty()
   finally:h.close()
   ok('actual planner and workflow exec failures separately refused')
   for i,pin in enumerate(PIN):
    with tempfile.TemporaryFile() as f:
     f.write(pin.read_bytes());f.flush();ro=os.open(f'/proc/self/fd/{f.fileno()}',os.O_RDONLY)
     im=list(images);im[i]=ro
     try:h=gate(exe,fds,im,args,322)
     finally:os.close(ro)
     try:
      os.pwrite(f.fileno(),b'BAD!',0);h.resume(h.id)
      out=BF.drain(h,8 if i==0 else 0)
      if i==0:empty()
      else:verify(fds,oracle,events,pub,out);clear()
     finally:h.close()
   ok('BG sealed source mutation cannot alter execution; BF mutation refused on independent re-admission')
   h=gate(exe,fds,images,args,322)
   try:
    next_dispatch(h);q=d/n;q.unlink();AJ.place(q,raw)
    h.resume(h.id);out=BF.drain(h,10)
    verify(fds,oracle,events,pub,out,10,13)
   finally:h.close();clear()
   ok('same-byte replacement after planning produces verified stale-token non-success, never implicit retry')
   # Full literal parser, tested with a separate temporary dispatcher embedding
   # deliberate native report stubs; never use or distribute these test images.
   spec=importlib.util.spec_from_file_location('bh_layout',ROOT/'r28bh/layout.py');L=importlib.util.module_from_spec(spec);spec.loader.exec_module(L)
   def stub(data):
    a=L.W.Image();a.h('bf01000000');a.rel('488d35','payload')
    a.h('ba'+L.u(len(data)).hex()+' b801000000 0f05 31ff b83c000000 0f05')
    a.label('payload');a.b.extend(data);code=a.finish()
    return L.W.linked([(0,0,code,len(code),16,0)],[])
   valid=BB.AO.expected(d,a,{n:(1,1,1)})
   row=json.loads(valid)['entries'][0]
   def plan(rows):
    return json.dumps({'snapshot':'leased-observed-stable','policy':'PZWPLAN1','entries':rows},separators=(',',':')).encode()+b'\n'
   def inject(data,code):
    q=t/'parser-test.elf';q.write_bytes(L.link_apps({'plan':stub(data)})['intent-dispatch.elf']);q.chmod(0o700)
    output(q,fds,images,args,code,preexec=AI.reject(74,trap=True));empty()
   for data in (valid[:-1],valid+b'x',valid.replace(b'"pair":1',b'"pair":0'),valid.replace(b'"bundle":1',b'"bundle":3'),
                valid.replace(b'retry-resync',b'preserve-invalid'),plan([row,row]),plan([{**row,'name':'z'},row]),
                plan([{**row,'name':'-bad'}]),plan([{**row,'token':'F'*64}]),valid.replace(b']}\n',b',]}\n'),
                plan([row,{**row,'name':'z','token':'b'*63}]),valid.replace(b'"journal":1',b'"journal":01')):
    inject(data,6)
   inject(plan([]),7);inject(plan([{**row,'name':'unselected'}]),7)
   ok('native parser test-only report stubs reject truncation, trailing bytes, state/action/token errors, duplicate and unsorted rows')
   # Actual maximum planner union of 256 names, selected row last.
   for q in (*d.iterdir(),*a.iterdir()):q.unlink()
   for i in range(255):pair(f'a{i:03d}'+('x'*60))
   pair('z'*64);ar=['z'*64,*args[1:]];tok2=BB.AO.token(d,a,ar[0])
   out=invoke(ar=ar);verify(fds,[ar[0],tok2,*ar[1:]],events,pub,out);clear()
   AJ.place(d/'overflow',b'x');invoke(5,ar);empty()
   ok('actual 256 maximal-name eligible rows dispatch last selection; 257th refuses')
   (d/'overflow').unlink()
   for q in (*d.iterdir(),*a.iterdir()):q.unlink()
   pair(n);oracle=[n,BB.AO.token(d,a,n),*args[1:]]
   out=invoke();verify(fds,oracle,events,pub,out)
   existing=[(q,q.read_bytes(),q.stat().st_ino) for q in (*events.iterdir(),*pub.iterdir())]
   invoke(8);invoke(8,[n,'alternate','final','10'])
   assert all(q.read_bytes()==data and q.stat().st_ino==ino for q,data,ino in existing)
   assert (events/'alternate').exists();clear()
   ok('both no-replace publication boundaries preserve exact prior evidence')
   for sig,code in ((signal.SIGINT,130),(signal.SIGTERM,143)):
    h=gate(exe,fds,images,args,322)
    try:os.kill(h.pid,sig);assert BF.drain(h,code)==b''
    finally:h.close();empty()
   h=gate(exe,fds,images,[*args[:-1],'1'],322)
   try:time.sleep(1.2);assert BF.drain(h,4)==b''
   finally:h.close();empty()
   h=gate(exe,fds,images,args,322)
   try:h.crash();assert os.read(h.rd,65536)==b''
   finally:h.close();empty()
   ok('actual cancellation, absolute timeout and parent SIGKILL before dispatch')
   h=gate(exe,fds,images,args,275,parent_only=True)
   try:h.fail(14);assert (events/'event').exists() and (pub/'final').exists()
   finally:h.close();clear()
   ok('final report transport failure preserves both completed evidence files')


  finally:
   for f in (*fds,*images):os.close(f)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
