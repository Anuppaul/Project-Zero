"""Independent fixed outcome oracle and kernel progress/output barriers."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,fcntl,select,time,signal,tempfile,resource,importlib.util,hashlib,socket
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('guarded_oracle',ROOT/'r28ap/test.py')
AP=importlib.util.module_from_spec(spec);spec.loader.exec_module(AP)
AO,AN,H,P,AK,AJ,AI,plan, pub,intent=AP.AO,AP.AN,AP.H,AP.P,AP.AK,AP.AJ,AP.AI,AP.plan,AP.pub,AP.intent
ZERO=(0,0,0,0,0);FULL=(1,4,4,4,1)
def expected(bfd,afd,name,tok,code,phases):
 d,a=os.fstat(bfd),os.fstat(afd);n=name.encode()
 body=struct.pack('<8s10I4Q64s32s',b'PZWOUT01',1,208,code,*phases,len(n),0,d.st_dev,d.st_ino,a.st_dev,a.st_ino,n,bytes.fromhex(tok))
 assert len(body)==176
 return body+hashlib.sha256(body).digest()
def recover(exe,bfd,afd,name,tok,code=0,phases=None,**kw):
 p,s=AK.spawn(exe,[name,tok],bfd,afd,**kw)
 try:
  out,err=p.communicate(timeout=15);assert (p.returncode,err)==(code,b''),(p.returncode,code,err)
  want=b'' if code in (1,14) else expected(bfd,afd,name,tok,code,phases if phases is not None else FULL if code==0 else ZERO)
  assert out==want,(out.hex(),want.hex());assert s.recv(1)==b'';return out
 finally:P.cleanup(p,s)
class Barrier(AP.Barrier):
 def finish(self,code,want):
  self.resume(self.id);deadline=time.monotonic()+15
  while time.monotonic()<deadline:
   pid,st=os.waitpid(self.pid,os.WNOHANG)
   if pid:
    self.reaped=True;assert os.WIFEXITED(st) and os.WEXITSTATUS(st)==code,(st,code)
    assert os.read(self.rd,65536)==want;return
   item=self.receive(.05)
   if item is not None:self.resume(item[0])
  raise AssertionError('barrier timeout')
def sink_child(exe,args,bfd,afd,out,guard=False):
 src=[fcntl.fcntl(x,fcntl.F_DUPFD_CLOEXEC,20) for x in (out,bfd,afd)]
 pid=os.fork()
 if pid==0:
  try:
   for f,d in zip(src,(1,4,5)):os.dup2(f,d)
   for f in src:os.close(f)
   if guard:AI.reject(74,trap=True)()
   os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name,*args],{})
  except BaseException:os._exit(111)
 for f in src:os.close(f)
 return pid
def reap(pid,code):
 deadline=time.monotonic()+10
 while time.monotonic()<deadline:
  q,st=os.waitpid(pid,os.WNOHANG)
  if q:assert os.WIFEXITED(st) and os.WEXITSTATUS(st)==code,(st,code);return
  time.sleep(.01)
 os.kill(pid,signal.SIGKILL);os.waitpid(pid,0);raise AssertionError('sink child timeout')
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=[]
 def ok(s):out.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);n='bundle';q=d/n;r=a/n
  def install(rows=[(1,0,0)],mode='summary'):
   b=H.expected(rows,mode);AJ.place(q,b);AJ.place(r,AK.record(d,n,b));return b
  def fresh():return intent(bfd,afd,d,a,n)
  def rec(tok,code=0,phases=None,**kw):return recover(exe,bfd,afd,n,tok,code,phases,**kw)
  def failure(tok,code):return rec(tok,code,preexec=AI.reject(74,trap=True))
  def receipt(tok,code,phases):return expected(bfd,afd,n,tok,code,phases)
  try:
   b=install();tok=fresh();bs=q.stat();rs=r.stat();proof=r.read_bytes()
   raw=rec(tok);assert raw==rec(tok);AJ.same(q,b,bs);AJ.same(r,proof,rs);assert fresh()==tok
   ok('canonical 208-byte success receipt, independent SHA-256 and repeat exact bytes')
   for pos in (0,31,63):
    wrong=tok[:pos]+('0' if tok[pos]!='0' else '1')+tok[pos+1:];failure(wrong,13)
   ok('wrong supplied token recorded with zero admission and phases before fsync')
   for v in ('','0'*63,'0'*65,'A'*64,'g'*64):
    failure(v,1)
   for name in ('','../bundle','a'*65,'.','a/b'):
    recover(exe,bfd,afd,name,tok,1,preexec=AI.reject(74,trap=True))
   for f1,f2 in ((bfd,bfd),(bfd,None)):
    recover(exe,f1,f2,n,tok,1,preexec=AI.reject(74,trap=True))
   ok('invalid argument or directory preflight no report and no sync')
   for path in (q,r):
    old=fresh();data=path.read_bytes();bak=path.with_name('old');path.rename(bak);AJ.place(path,data);bak.unlink()
    failure(old,13);rec(fresh())
   ok('stale same-byte replacement of either target reported without sync')
   for path in (q,r):
    old=fresh();st=path.stat();os.utime(path,ns=(st.st_atime_ns,st.st_mtime_ns+1000000));failure(old,13)
   ok('stale metadata on either target reported without sync')
   old=fresh();install([(9,9,9)]);failure(old,13);rec(fresh())
   ok('fresh matched proof changes input token, old outcome refused')
   old=fresh();AJ.place(q,H.expected([(8,8,8)],'summary'));failure(old,9);failure(AO.token(d,a,n),9)
   install();old=fresh();data=r.read_bytes();AJ.place(r,data[:-1]+bytes([data[-1]^1]));failure(old,9);failure(AO.token(d,a,n),9)
   ok('independent mismatch or corrupt journal produce invalid-evidence outcome')
   for path in (q,r):
    install();old=fresh();data=path.read_bytes();path.unlink();failure(old,9)
    path.symlink_to('absent');failure(old,9);path.unlink();os.mkfifo(path,0o600);failure(old,9);path.unlink();AJ.place(path,data)
   ok('missing, symlink and FIFO target outcomes preserve all remaining evidence')
   install();tok=fresh();h=Barrier(exe,[n,tok],bfd,afd,74)
   try:
    AN.probe(d,blocked=True);AN.probe(a,blocked=True);AO.run(plan,bfd,afd,d,a,code=12);rec(tok,12);AN.publisher_status(pub,bfd,afd,12,'other')
    h.finish(0,receipt(tok,0,FULL));assert h.observed==[3,5,6,4],h.observed;AN.probe(d);AN.probe(a)
   finally:h.close()
   ok('four actual fsync syscalls ordered, exclusive leases and competing busy outcome')
   for i,fd in enumerate((3,5,6,4),1):
    rec(tok,8,(1,i,i-1,i-1,0),preexec=AI.reject(74,16,fd))
   assert fresh()==tok;ok('failure at each sync records attempted but not completed or checked phase')
   for stage in range(4):
    install();tok=fresh();h=Barrier(exe,[n,tok],bfd,afd,74)
    try:
     for _ in range(stage):
      h.resume(h.id);item=h.receive(5);assert item is not None;h.id,_=item
     st=q.stat();os.utime(q,ns=(st.st_atime_ns,st.st_mtime_ns+1000000))
     h.finish(8,receipt(tok,8,(1,stage+1,stage+1,stage,0)));assert h.observed==[3,5,6,4][:stage+1],h.observed
    finally:h.close()
   ok('mutation at each sync records successful syscall but failed postcheck')
   for path in (q,r):
    install();tok=fresh();h=Barrier(exe,[n,tok],bfd,afd,74)
    try:
     data=path.read_bytes();moved=path.with_name('retained');path.rename(moved);AJ.place(path,data)
     h.finish(8,receipt(tok,8,(1,1,1,0,0)));assert h.observed==[3];assert moved.read_bytes()==data and path.read_bytes()==data;moved.unlink()
    finally:h.close()
   ok('same-byte replacement after admission records uncertainty, not success')
   install();tok=fresh();rec(tok,8,(1,4,4,4,0),preexec=AI.reject(8))
   ok('all four syncs checked but terminal reread failure cannot report success')
   rec(tok,3,preexec=AI.reject(73));AN.probe(d);AN.probe(a)
   fcntl.flock(afd,fcntl.LOCK_SH|fcntl.LOCK_NB)
   try:rec(tok,12);AN.probe(d);AN.probe(a,blocked=True)
   finally:fcntl.flock(afd,fcntl.LOCK_UN)
   ok('lease fault and second lease busy report no sync, caller lock preserved')
   rec(tok,3,preexec=AI.reject(436));ok('early unrelated descriptor closure failure report no sync')
   h=Barrier(exe,[n,tok],bfd,afd,17)
   try:
    st=q.stat();os.utime(q,ns=(st.st_atime_ns,st.st_mtime_ns+1000000))
    h.finish(13,receipt(tok,13,ZERO));AN.probe(d);AN.probe(a)
   finally:h.close()
   ok('pre-admission mutation outcome binds rejected input token, no phase progress')
   install();tok=fresh();h=Barrier(exe,[n,tok],bfd,afd,1,True)
   try:
    AN.probe(d,blocked=True);AN.probe(a,blocked=True);AO.run(plan,bfd,afd,d,a,code=12);rec(tok,12)
    h.finish(0,receipt(tok,0,FULL));assert h.observed==[1];AN.probe(d);AN.probe(a)
   finally:h.close()
   ok('exclusive leases persist through final actual outcome pipe write')
   for nr in (74,1):
    h=Barrier(exe,[n,tok],bfd,afd,nr,True)
    try:h.crash();assert os.read(h.rd,65536)==b'';AN.probe(d);AN.probe(a)
    finally:h.close()
   assert fresh()==tok;rec(tok)
   ok('SIGKILL at sync or report boundary yields no receipt, leases released, retry explicit')
   rec(tok,14,preexec=AI.reject(1,16,1));AN.probe(d);AN.probe(a)
   rd,wr=os.pipe();os.close(rd)
   try:pid=sink_child(exe,[n,tok],bfd,afd,wr);reap(pid,14)
   finally:os.close(wr)
   ok('write syscall denial and actual closed pipe distinguished as report delivery failure')
   # Regular, read-only and nonblocking stdout denied before sync.
   f=Path(t)/'output';AJ.place(f,b'sentinel');st=f.stat();fd=os.open(f,os.O_WRONLY)
   try:reap(sink_child(exe,[n,tok],bfd,afd,fd,True),1)
   finally:os.close(fd)
   AJ.same(f,b'sentinel',st)
   rd,wr=os.pipe()
   try:
    reap(sink_child(exe,[n,tok],bfd,afd,rd,True),1)
    flags=fcntl.fcntl(wr,fcntl.F_GETFL)|os.O_NONBLOCK;fcntl.fcntl(wr,fcntl.F_SETFL,flags)
    reap(sink_child(exe,[n,tok],bfd,afd,wr,True),1);assert fcntl.fcntl(wr,fcntl.F_GETFL)==flags
   finally:os.close(rd);os.close(wr)
   ss,peer=socket.socketpair()
   try:reap(sink_child(exe,[n,tok],bfd,afd,ss.fileno(),True),1)
   finally:ss.close();peer.close()
   ok('regular file, read-only pipe, nonblocking pipe and socket sinks rejected before sync')
   p,s=AK.spawn(exe,[n,tok],bfd,afd,preexec=AI.reject(13))
   try:
    o,e=p.communicate(timeout=5);assert (p.returncode,o,e)==(3,b'',b'')
   finally:P.cleanup(p,s)
   ok('SIGPIPE disposition admission failure returns early I/O without report')
   f=Path(t)/'fifo';os.mkfifo(f,0o600);rd=os.open(f,os.O_RDONLY|os.O_NONBLOCK);wr=os.open(f,os.O_WRONLY)
   try:
    reap(sink_child(exe,[n,tok],bfd,afd,wr),0);assert os.read(rd,208)==receipt(tok,0,FULL)
   finally:os.close(rd);os.close(wr)
   ok('actual filesystem FIFO receives exact complete outcome record')
   # Real kernel pipe backpressure; fill capacity then wait until blocked under leases.
   rd,wr=os.pipe();pid=None
   try:
    cap=fcntl.fcntl(wr,fcntl.F_GETPIPE_SZ);fill=b'Z'*cap;assert os.write(wr,fill)==cap
    pid=sink_child(exe,[n,tok],bfd,afd,wr)
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
     fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
     try:
      try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
      except BlockingIOError:break
     finally:os.close(fd)
     time.sleep(.01)
    else:raise AssertionError('lease not acquired')
    time.sleep(.05);assert os.waitpid(pid,os.WNOHANG)==(0,0);AN.probe(d,blocked=True);AN.probe(a,blocked=True)
    got=b''
    while len(got)<cap:got+=os.read(rd,cap-len(got))
    assert got==fill;reap(pid,0);pid=None;assert os.read(rd,208)==receipt(tok,0,FULL)
    AN.probe(d);AN.probe(a)
   finally:
    if pid is not None:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
    os.close(rd);os.close(wr)
   ok('actual full pipe backpressure preserves lease until exact record delivered')
   for mode in ('summary','profile'):
    for rows in ([],[(999999,123456,345678)]*3120):
     install(rows,mode);rec(fresh())
   ok('both selectors zero and 3120 rows preserve exact outcome')
   old=fresh();a2=Path(t)/'second';a2.mkdir(mode=0o700);AJ.place(a2/n,r.read_bytes());fd2=os.open(a2,os.O_RDONLY|os.O_DIRECTORY)
   try:recover(exe,bfd,fd2,n,old,13,preexec=AI.reject(74,trap=True));recover(exe,bfd,fd2,n,AO.token(d,a2,n))
   finally:os.close(fd2)
   ok('receipt independently binds supplied token and actual authority inode')
   n='a'+'z'*63;q=d/n;r=a/n;install();tok=AO.token(d,a,n);rec(tok)
   ok('maximum 64-byte name encoded without truncation or padding ambiguity')
  finally:os.close(bfd);os.close(afd)
 report.write_text('\n'.join(out)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
