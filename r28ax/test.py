"""Independent exact PZRSOUT1 oracle and real sync phase barriers."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,fcntl,select,time,signal,tempfile,resource,importlib.util,stat,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('resync_oracle',ROOT/'r28aw/test.py')
AW=importlib.util.module_from_spec(spec);spec.loader.exec_module(AW)
AV,AU,AT,H,P,AI,AJ,AK,AN,AO,plan,produce,intent=AW.AV,AW.AU,AW.AT,AW.H,AW.P,AW.AI,AW.AJ,AW.AK,AW.AN,AW.AO,AW.plan,AW.produce,AW.intent
publisher,inspector=AW.publisher,AW.inspector
ZERO=(0,0,0,0);FULL=(1,2,2,2)
def expected(bfd,afd,ofd,a,code,phases):
 n,tok,st,name,digest,dev,ino=a
 n=n.encode();name=name.encode()
 ds=[os.fstat(fd) for fd in (bfd,afd,ofd)]
 body=struct.pack('<8s10I8Q32s32s64s64s',b'PZRSOUT1',1,336,code,*phases,int(st),len(n),len(name),*(x for s in ds for x in (s.st_dev,s.st_ino)),int(dev),int(ino),bytes.fromhex(tok),bytes.fromhex(digest),n,name)
 assert len(body)==304
 return body+hashlib.sha256(body).digest()
def outcome(exe,bfd,afd,ofd,n,tok,st,q,raw,code=0,phases=None,digest=None,device=None,inode=None,name=None,silent=False,**kw):
 a=AW.args(n,tok,st,q,raw,digest,device,inode,name)
 want=b'' if code in (1,14) or silent else expected(bfd,afd,ofd,a,code,phases if phases is not None else FULL if code in (0,10) else ZERO)
 actual,out=AU.observed(exe,a,bfd,afd,ofd,**kw)
 assert actual==code<<8,(actual,code,out,a);assert out==want,(out.hex(),want.hex())
 return out
class Barrier(AU.Barrier):
 def fail(self,code,want):
  fcntl.ioctl(self.listener,0xc0182101,struct.pack('<QqiI',self.id,0,-5,0))
  _,st=os.waitpid(self.pid,0);self.reaped=True;assert st==code<<8,(st,code)
  assert os.read(self.rd,65536)==want
def sink_child(exe,a,bfd,afd,ofd,out,guard=False):
 src=[fcntl.fcntl(x,fcntl.F_DUPFD_CLOEXEC,20) for x in (out,bfd,afd,ofd)]
 pid=os.fork()
 if pid==0:
  try:
   for fd,d in zip(src,(1,4,5,6)):os.dup2(fd,d)
   for fd in src:os.close(fd)
   if guard:AI.reject(74,trap=True)()
   os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name,*a],{})
  except BaseException:os._exit(111)
 for fd in src:os.close(fd)
 return pid
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);o=Path(t)/'events';o.mkdir(mode=0o700);ofd=os.open(o,os.O_RDONLY|os.O_DIRECTORY);n='bundle';q=o/'event'
  b=H.expected([(1,0,0)],'summary');AJ.place(d/n,b);AJ.place(a/n,AK.record(d,n,b))
  tok=intent(bfd,afd,d,a,n);st,raw=produce(bfd,afd,n,tok)
  def run(code=0,packet=raw,status=st,**kw):return outcome(exe,bfd,afd,ofd,n,tok,status,q,packet,code,**kw)
  def clear():
   for p in o.iterdir():
    if p.is_dir() and not p.is_symlink():p.rmdir()
    else:p.unlink()
  def place(packet=raw):AJ.place(q,packet)
  def barrier(nr=74):
   ar=AW.args(n,tok,st,q,raw);h=Barrier(exe,ar,bfd,afd,ofd,b'',nr);return h,ar
  def rec(ar,code,ph):return expected(bfd,afd,ofd,ar,code,ph)
  def no_sync(code,packet=raw,status=st,**kw):return run(code,packet,status,preexec=AI.reject(74,trap=True),**kw)
  try:
   AU.publish(publisher,bfd,afd,ofd,n,tok,st,raw)
   observed=json.loads(AV.inspect(inspector,bfd,afd,ofd,n,tok,st,q,raw))
   exp=dict(digest=observed['envelope']['envelope_body_sha256'],device=observed['stored_device'],inode=observed['stored_inode'])
   before=AV.meta(q);receipt=run(**exp);assert AV.meta(q)==before;assert run(**exp)==receipt;assert AV.meta(q)==before;clear()
   ok('actual published and inspected evidence yields exact 336-byte SHA-256 success record and unchanged metadata')
   for status,ph in [(3,AT.AQ.ZERO),(9,AT.AQ.ZERO),(12,AT.AQ.ZERO),(13,AT.AQ.ZERO),(8,(1,4,4,4,0))]:
    pkt=AT.AS.expected(bfd,afd,n,tok,status,ph);AU.publish(publisher,bfd,afd,ofd,n,tok,2560,pkt,code=10);run(10,pkt,2560);clear()
   ok('all five historical non-success outcomes preserve full resync counters and exit 10')
   for stage in (0,1,2):
    h=AU.Barrier(publisher,[n,tok,str(st),'event'],bfd,afd,ofd,raw,74)
    try:
     for _ in range(stage):h.next()
     h.fail(3 if stage==0 else 8)
     if stage==0:no_sync(7)
     else:
      observed=json.loads(AV.inspect(inspector,bfd,afd,ofd,n,tok,st,q,raw))
      run(digest=observed['envelope']['envelope_body_sha256'],device=observed['stored_device'],inode=observed['stored_inode'])
    finally:h.close();clear()
   ok('actual prior publisher uncertainty recorded as fresh completed resync; prelink absent zero counters')
   place();old=q.stat()
   for pos in (0,31,63):
    h=raw[-32:].hex();no_sync(13,digest=h[:pos]+('0' if h[pos]!='0' else '1')+h[pos+1:])
   no_sync(13,device=old.st_dev^1);no_sync(13,inode=old.st_ino^1)
   q.rename(o/'old');place();no_sync(13,device=old.st_dev,inode=old.st_ino);clear()
   ok('wrong expected digest or identity and stale same-byte replacement recorded as nonadmitted')
   place()
   for v in ('','0'*63,'0'*65,'A'*64,'g'*64):no_sync(1,digest=v)
   for v in ('','00','01','-1','+1','1x',' 1','18446744073709551616','99999999999999999999999999999999999999'):
    no_sync(1,device=v);no_sync(1,inode=v)
   for v in ('0','18446744073709551615','9223372036854775808'):no_sync(13,inode=v)
   clear();ok('malformed invocation no receipt; valid max-width identities preserved in refusal record')
   for i in range(len(raw)):
    v=bytearray(raw);v[i]^=1;place(bytes(v));no_sync(9,bytes(v))
   clear();ok('619 stored corruption positions produce exact zero-stage invalid-evidence records')
   for i in range(len(raw)):place(raw[:i]);no_sync(9,raw[:i],digest=raw[-32:].hex())
   for v in (raw+b'x',raw*2,b'x'*849):place(v);no_sync(9,v)
   clear();ok('619 truncations and trailing/oversized data produce exact refusal records')
   for off in (16,20,32,64,96,304,400):
    v=AT.edit(raw,off,bytes([raw[off]^1]));place(v);no_sync(9,v)
   place();no_sync(13,raw,2560);outcome(exe,bfd,afd,ofd,n,'0'*64,st,q,raw,13,preexec=AI.reject(74,trap=True));clear()
   ok('rehashed inconsistent evidence and wrong historical context report zero stages')
   no_sync(7)
   for kind in ('symlink','fifo','directory','hardlink','mode'):
    if kind=='symlink':q.symlink_to(d/n)
    elif kind=='fifo':os.mkfifo(q,0o600)
    elif kind=='directory':q.mkdir(mode=0o700)
    elif kind=='hardlink':place();os.link(q,o/'other')
    else:place();q.chmod(0o640)
    old=q.lstat();no_sync(9);assert q.lstat()==old;clear()
   ok('absent and unsafe file shapes reported without sync or modification')
   place()
   for bad in ('','../event','a/b','a'*65,'.','..','-first'):no_sync(1,name=bad)
   for fd in (None,bfd,afd):outcome(exe,bfd,afd,fd,n,tok,st,q,raw,1)
   o.chmod(0o770)
   try:no_sync(1)
   finally:o.chmod(0o700)
   clear();ok('invalid name and initial directory authority produce no record')
   place()
   for nr in (257,262,17):run(3,preexec=AI.reject(nr))
   for nr in (436,13):run(3,silent=True,preexec=AI.reject(nr))
   clear();ok('actual pre-sync I/O outcome recorded; pre-report setup failure silent')
   place();before=AV.meta(q);h,ar=barrier()
   try:h.next();h.finish(0,rec(ar,0,FULL));assert h.observed==[0,6],h.observed;assert AV.meta(q)==before
   finally:h.close();clear()
   ok('actual ordered fsync raw record counters match both kernel barriers')
   for stage in range(2):
    place();before=AV.meta(q);h,ar=barrier()
    try:
     if stage:h.next()
     h.fail(8,rec(ar,8,(1,stage+1,stage,stage)));assert AV.meta(q)==before
    finally:h.close();clear()
   ok('actual failed fsync stages record attempted but not completed or checked')
   for index in (2,3):
    place();before=AV.meta(q);h,ar=barrier(17)
    try:
     for _ in range(index):h.next()
     h.fail(8,rec(ar,8,(1,index-1,index-1,index-2)));assert AV.meta(q)==before
    finally:h.close();clear()
   ok('actual post-sync reread faults record completed but not checked')
   place();h,ar=barrier(17)
   try:
    h.next();q.write_bytes(bytes([raw[0]^1])+raw[1:]);h.finish(8,rec(ar,8,ZERO));assert h.observed==[0,0]
   finally:h.close();clear()
   ok('pre-sync second-read mutation reported as nonadmitted uncertainty')
   for stage in (0,1):
    for mutation in ('bytes','samebytes','mode','mtime','atime','hardlink','symlink','missing'):
     place();h,ar=barrier()
     try:
      if stage:h.next()
      if mutation=='bytes':q.write_bytes(bytes([raw[0]^1])+raw[1:])
      elif mutation=='samebytes':q.rename(o/'old');place()
      elif mutation=='mode':q.chmod(0o640)
      elif mutation=='mtime':s=q.stat();os.utime(q,ns=(s.st_atime_ns,s.st_mtime_ns+1000000))
      elif mutation=='atime':s=q.stat();os.utime(q,ns=(s.st_atime_ns+1000000,s.st_mtime_ns))
      elif mutation=='hardlink':os.link(q,o/'other')
      elif mutation=='symlink':q.rename(o/'old');q.symlink_to('old')
      else:q.unlink()
      h.finish(8,rec(ar,8,(1,stage+1,stage+1,stage)));assert len(h.observed)==stage+1
     finally:h.close();clear()
   ok('all actual file mutation races record exact completed-but-not-checked stage')
   for directory in (d,a,o):
    for stage in (0,1):
     place();h,ar=barrier()
     try:
      if stage:h.next()
      directory.chmod(0o770);h.finish(8,rec(ar,8,(1,stage+1,stage+1,stage)));assert len(h.observed)==stage+1
     finally:h.close();directory.chmod(0o700);clear()
   ok('all three authority mutations at both sync stages record exact uncertainty')
   for stage in (0,1):
    place();before=AV.meta(q);h,ar=barrier()
    try:
     if stage:h.next()
     h.crash();assert os.read(h.rd,65536)==b'';assert AV.meta(q)==before;run()
    finally:h.close();clear()
   ok('SIGKILL at both sync boundaries no receipt; retry yields full record')
   place();h,ar=barrier();moved=o.with_name('moved')
   try:o.rename(moved);o.mkdir(mode=0o700);h.finish(0,rec(ar,0,FULL));assert not list(o.iterdir())
   finally:h.close();o.rmdir();moved.rename(o);clear()
   ok('held storage directory rename preserves receipt identity')
   place();before=AV.meta(q);run(14,preexec=AI.reject(1,16,1));assert AV.meta(q)==before
   run(14,digest='0'*64,preexec=AI.reject(1,16,1));clear()
   ok('receipt delivery failure distinct exit 14 for success and refusal')
   place();ar=AW.args(n,tok,st,q,raw);rd,wr=os.pipe();os.close(rd)
   try:AT.AQ.reap(sink_child(exe,ar,bfd,afd,ofd,wr),14)
   finally:os.close(wr)
   rd,wr=os.pipe()
   try:
    flags=fcntl.fcntl(wr,fcntl.F_GETFL)|os.O_NONBLOCK;fcntl.fcntl(wr,fcntl.F_SETFL,flags)
    AT.AQ.reap(sink_child(exe,ar,bfd,afd,ofd,wr,True),1);assert fcntl.fcntl(wr,fcntl.F_GETFL)==flags
   finally:os.close(rd);os.close(wr)
   regular=o/'regular';fd=os.open(regular,os.O_CREAT|os.O_WRONLY,0o600)
   try:AT.AQ.reap(sink_child(exe,ar,bfd,afd,ofd,fd,True),1);assert regular.stat().st_size==0
   finally:os.close(fd)
   clear();ok('actual closed pipe exit 14; regular and nonblocking sinks refused before sync')
   place();h,ar=barrier(60)
   try:
    assert os.read(h.rd,65536)==rec(ar,0,FULL);h.crash()
   finally:h.close();clear()
   ok('actual complete receipt followed by SIGKILL before exit is not normal completion')
   place();(d/n).unlink();(a/n).unlink()
   for nr in (73,57,265,263,91,322):run(preexec=AI.reject(nr,trap=True))
   clear();ok('no target recovery, flock fork link unlink chmod or child exec')
   p=o/('x'*64);AJ.place(p,raw);outcome(exe,bfd,afd,ofd,n,tok,st,p,raw);clear()
   ok('maximum stored basename record exact padding and digest')
  finally:os.close(bfd);os.close(afd);os.close(ofd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
