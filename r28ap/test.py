"""Independent plan-token admission, kernel sync order, and mutation tests."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,fcntl,select,time,signal,tempfile,resource,importlib.util,json
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('plan_oracle',ROOT/'r28ao/test.py')
AO=importlib.util.module_from_spec(spec);spec.loader.exec_module(AO)
AN,H,P,AK,AJ,AI=AO.AN,AO.H,AO.P,AO.AK,AO.AJ,AO.AI
plan=ROOT/'r28ao/fixtures/recovery-plan.elf'
pub=ROOT/'r28an/fixtures/leased-publisher.elf'
def recover(exe,bfd,afd,name,tok,code=0,**kw):
 p,s=AK.spawn(exe,[name,tok],bfd,afd,**kw)
 try:
  o,e=p.communicate(timeout=15);assert (p.returncode,o,e)==(code,b'',b''),(p.returncode,code,o,e)
  assert s.recv(1)==b''
 finally:P.cleanup(p,s)
def intent(bfd,afd,d,a,n):
 raw=AO.run(plan,bfd,afd,d,a,{n:(1,1,1)})
 tok=json.loads(raw)['entries'][0]['token'];assert tok==AO.token(d,a,n);return tok
class Barrier(AN.Held):
 def __init__(self,*args,**kw):
  self.observed=[];super().__init__(*args,**kw)
 def receive(self,timeout):
  if not select.select([self.listener],[],[],timeout)[0]:return
  req=bytearray(80)
  try:fcntl.ioctl(self.listener,0xc0502100,req,True)
  except FileNotFoundError:return
  id,tid,flags,nr,arch,ip,arg=struct.unpack_from('<QIIiIQQ',req)
  assert nr==self.nr;self.observed.append(arg);return id,tid
 def finish(self,code=0):
  self.resume(self.id);deadline=time.monotonic()+15
  while time.monotonic()<deadline:
   pid,st=os.waitpid(self.pid,os.WNOHANG)
   if pid:
    self.reaped=True;assert os.WIFEXITED(st) and os.WEXITSTATUS(st)==code,(st,code)
    assert os.read(self.rd,65536)==b'';return
   item=self.receive(.05)
   if item is not None:self.resume(item[0])
  raise AssertionError('barrier timeout')
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=[]
 def ok(s):out.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);n='bundle';q=d/n;r=a/n
  def install(rows=[(1,0,0)],mode='summary'):
   b=H.expected(rows,mode);AJ.place(q,b);AJ.place(r,AK.record(d,n,b));return b
  def fresh():return intent(bfd,afd,d,a,n)
  def no_sync(tok,code):recover(exe,bfd,afd,n,tok,code,preexec=AI.reject(74,trap=True))
  try:
   b=install();tok=fresh();bs=q.stat();rs=r.stat();proof=r.read_bytes()
   recover(exe,bfd,afd,n,tok);AJ.same(q,b,bs);AJ.same(r,proof,rs);assert fresh()==tok
   ok('planner-issued token exact successful sync, same evidence and repeat token')
   h=Barrier(exe,[n,tok],bfd,afd,74)
   try:
    AN.probe(d,blocked=True);AN.probe(a,blocked=True)
    AO.run(plan,bfd,afd,d,a,code=12);recover(exe,bfd,afd,n,tok,12);AN.publisher_status(pub,bfd,afd,12,'other')
    h.finish();assert h.observed==[2,5,3,4],h.observed;AN.probe(d);AN.probe(a)
    ok('actual four sync kernel barriers: journal, authority dir, bundle, bundle dir; exclusive through completion')
   finally:h.close()
   for s in (0,31,63):
    wrong=tok[:s]+('0' if tok[s]!='0' else '1')+tok[s+1:];no_sync(wrong,13)
   ok('first middle last token alterations refused before any fsync')
   for v in ('','0'*63,'0'*65,'A'*64,'g'*64,'-1'*32,' ' *64):
    no_sync(v,1)
   for name in ('','../bundle','a'*65,'.','a/b'):
    recover(exe,bfd,afd,name,tok,1,preexec=AI.reject(74,trap=True))
   ok('strict lowercase token and canonical name grammar')
   for path in (q,r):
    old=fresh();data=path.read_bytes();bak=path.with_name('old');path.rename(bak);AJ.place(path,data);bak.unlink()
    no_sync(old,13);recover(exe,bfd,afd,n,fresh())
   ok('same-byte inode replacement of either target invalidates old token')
   for path in (q,r):
    old=fresh();st=path.stat();os.utime(path,ns=(st.st_atime_ns,st.st_mtime_ns+1000000))
    no_sync(old,13);recover(exe,bfd,afd,n,fresh())
   ok('metadata-only changes to either file invalidate token')
   old=fresh();install([(9,9,9)]);no_sync(old,13);recover(exe,bfd,afd,n,fresh())
   ok('new independently matched proof requires fresh intent')
   old=fresh();AJ.place(q,H.expected([(8,8,8)],'summary'))
   no_sync(old,9);no_sync(AO.token(d,a,n),9)
   ok('changed bundle with valid but mismatched independent journal refuses even oracle token')
   install();old=fresh();data=r.read_bytes();AJ.place(r,data[:-1]+bytes([data[-1]^1]))
   no_sync(old,9);no_sync(AO.token(d,a,n),9)
   ok('altered independent proof refused even if token recomputed')
   for path in (q,r):
    install();old=fresh();data=path.read_bytes();path.unlink();no_sync(old,9)
    path.symlink_to('absent');no_sync(old,9);path.unlink();os.mkfifo(path,0o600);no_sync(old,9);path.unlink();AJ.place(path,data)
   ok('missing, symlink and FIFO targets fail before sync, no recreation')
   install();old=fresh()
   for fd in (2,5,3,4):recover(exe,bfd,afd,n,old,8,preexec=AI.reject(74,16,fd))
   assert fresh()==old;ok('failure at each of four actual sync stages is uncertain and preserves evidence')
   recover(exe,bfd,afd,n,old,3,preexec=AI.reject(73));AN.probe(d);AN.probe(a)
   fcntl.flock(afd,fcntl.LOCK_SH|fcntl.LOCK_NB)
   try:recover(exe,bfd,afd,n,old,12);AN.probe(d);AN.probe(a,blocked=True)
   finally:fcntl.flock(afd,fcntl.LOCK_UN)
   ok('lease denial and second-lock contention preserve caller lock and release first')
   for f1,f2,code in ((bfd,bfd,1),(bfd,None,1),(afd,bfd,9)):
    recover(exe,f1,f2,n,old,code)
   ok('same or missing directory authority and role swap refused')
   # Observable uncooperative mutation after sync admission => uncertainty.
   for path in (q,r):
    install();old=fresh();h=Barrier(exe,[n,old],bfd,afd,74)
    try:
     st=path.stat();os.utime(path,ns=(st.st_atime_ns,st.st_mtime_ns+1000000))
     h.finish(8);assert h.observed==[2],h.observed;AN.probe(d);AN.probe(a)
    finally:h.close()
   ok('metadata mutation of held bundle or journal at first sync stops subsequent syncs')
   for stage in (1,2,3):
    install();old=fresh();h=Barrier(exe,[n,old],bfd,afd,74)
    try:
     for _ in range(stage):
      h.resume(h.id);item=h.receive(5);assert item is not None;h.id,_=item
     st=q.stat();os.utime(q,ns=(st.st_atime_ns,st.st_mtime_ns+1000000))
     h.finish(8);assert h.observed==[2,5,3,4][:stage+1],h.observed
    finally:h.close()
   ok('mutation at each later sync boundary produces uncertainty and stops remaining syncs')
   for path in (q,r):
    install();old=fresh();h=Barrier(exe,[n,old],bfd,afd,74)
    try:
     data=path.read_bytes();moved=path.with_name('retained');path.rename(moved);AJ.place(path,data)
     h.finish(8);assert h.observed==[2];assert moved.read_bytes()==data and path.read_bytes()==data;moved.unlink()
    finally:h.close()
   ok('same-byte namespace replacement at admitted sync barrier preserves replacement and retained inode')
   install();old=fresh();h=Barrier(exe,[n,old],bfd,afd,17)
   try:
    st=q.stat();os.utime(q,ns=(st.st_atime_ns,st.st_mtime_ns+1000000))
    h.finish(13);AN.probe(d);AN.probe(a)
   finally:h.close()
   ok('actual pread barrier mutation before token admission refuses stale token')
   install();old=fresh();h=Barrier(exe,[n,old],bfd,afd,74)
   try:h.crash();AN.probe(d);AN.probe(a);assert fresh()==old;recover(exe,bfd,afd,n,old)
   finally:h.close()
   ok('SIGKILL at sync boundary releases both leases; explicit retry works')
   for mode in ('summary','profile'):
    for rows in ([],[(999999,123456,345678)]*3120):
     install(rows,mode);recover(exe,bfd,afd,n,fresh())
   ok('both report selectors at zero and maximum 3120 rows')
   # Rename directory authority, explicit descriptors and inode remain same.
   old=fresh();moved=d.with_name('moved');d.rename(moved);d.mkdir(mode=0o700)
   recover(exe,bfd,afd,n,old);assert not list(d.iterdir());d.rmdir();moved.rename(d)
   ok('directory rename retains token-bound explicit inode authority')
   # Same bytes and name under different authority inode cannot use original token.
   a2=Path(t)/'second';a2.mkdir(mode=0o700);AJ.place(a2/n,r.read_bytes());fd2=os.open(a2,os.O_RDONLY|os.O_DIRECTORY)
   try:recover(exe,bfd,fd2,n,old,13,preexec=AI.reject(74,trap=True));recover(exe,bfd,fd2,n,AO.token(d,a2,n))
   finally:os.close(fd2)
   ok('token binds independent authority directory inode')
  finally:os.close(bfd);os.close(afd)
 report.write_text('\n'.join(out)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
