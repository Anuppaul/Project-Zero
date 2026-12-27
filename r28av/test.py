"""Independent stored-envelope oracle, actual publisher and kernel barriers."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,fcntl,select,time,signal,tempfile,resource,importlib.util,stat,json
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('publication_oracle',ROOT/'r28au/test.py')
AU=importlib.util.module_from_spec(spec);spec.loader.exec_module(AU)
AT,H,P,AI,AJ,AK,AN,AO,plan,produce,intent=AU.AT,AU.H,AU.P,AU.AI,AU.AJ,AU.AK,AU.AN,AU.AO,AU.plan,AU.produce,AU.intent
publisher=ROOT/'r28au/fixtures/envelope-publish.elf'
def want(q,raw,st,name=None):
 s=q.stat()
 return json.dumps(dict(inspection='stored-envelope-consistent',stored_name=name or q.name,stored_device=s.st_dev,stored_inode=s.st_ino,stored_bytes=len(raw),envelope=json.loads(AT.want(raw,st))),separators=(',',':')).encode()+b'\n'
def inspect(exe,bfd,afd,ofd,n,tok,st,q,raw,code=0,stored_name=None,**kw):
 name=q.name if stored_name is None else stored_name
 expected=want(q,raw,int(st),name) if code in (0,10) else b''
 actual,out=AU.observed(exe,[n,tok,str(st),name],bfd,afd,ofd,**kw)
 assert actual==code<<8,(actual,code,out);assert out==expected,(out,expected)
 return out
def meta(q):
 s=q.stat();return s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);o=Path(t)/'events';o.mkdir(mode=0o700);ofd=os.open(o,os.O_RDONLY|os.O_DIRECTORY);n='bundle';q=o/'event'
  b=H.expected([(1,0,0)],'summary');AJ.place(d/n,b);AJ.place(a/n,AK.record(d,n,b))
  tok=intent(bfd,afd,d,a,n);st,raw=produce(bfd,afd,n,tok)
  def run(code=0,packet=raw,status=st,**kw):return inspect(exe,bfd,afd,ofd,n,tok,status,q,packet,code,**kw)
  def clear():
   for p in o.iterdir():
    if p.is_dir() and not p.is_symlink():p.rmdir()
    else:p.unlink()
  def place(packet=raw):AJ.place(q,packet)
  def barrier(nr=17):return AU.Barrier(exe,[n,tok,str(st),'event'],bfd,afd,ofd,b'',nr)
  try:
   AU.publish(publisher,bfd,afd,ofd,n,tok,st,raw);os.utime(q,ns=(1_000_000_000,2_000_000_000));before=meta(q);run();assert meta(q)==before;assert q.read_bytes()==raw;clear()
   ok('actual native publication independently inspected; exact bytes and all file timestamps retained')
   for status,ph in [(3,AT.AQ.ZERO),(9,AT.AQ.ZERO),(12,AT.AQ.ZERO),(13,AT.AQ.ZERO),(8,(1,4,4,4,0))]:
    pkt=AT.AS.expected(bfd,afd,n,tok,status,ph);AU.publish(publisher,bfd,afd,ofd,n,tok,2560,pkt,code=10);run(10,pkt,2560);clear()
   ok('all admitted non-success envelopes independently inspected with exit 10')
   for i in range(len(raw)):
    v=bytearray(raw);v[i]^=1;place(bytes(v));run(9,bytes(v))
   clear();ok('every one of 619 stored byte corruptions rejected')
   for i in range(len(raw)):
    place(raw[:i]);run(9,raw[:i])
   for v in (raw+b'x',raw*2,b'x'*849):place(v);run(9,v)
   clear();ok('all 619 truncations and oversized or trailing stored input rejected')
   for off in range(32,96):
    v=AT.edit(raw,off,bytes([raw[off]^1]));place(v);run(9,v)
   for off in (16,20,96,120,304,400):
    v=AT.edit(raw,off,bytes([raw[off]^1]));place(v);run(9,v)
   clear();ok('rehashed embedded identity, receipt and canonical JSON modifications rejected')
   place();run(13,raw,2560);inspect(exe,bfd,afd,ofd,n,'0'*64,st,q,raw,13)
   inspect(exe,afd,bfd,ofd,n,tok,st,q,raw,13);clear()
   ok('explicit historical token, supervisor status and ordered directory context enforced')
   run(7);assert not list(o.iterdir())
   for kind in ('symlink','fifo','directory','hardlink','mode'):
    if kind=='symlink':q.symlink_to(d/n)
    elif kind=='fifo':os.mkfifo(q,0o600)
    elif kind=='directory':q.mkdir(mode=0o700)
    elif kind=='hardlink':place();os.link(q,o/'other')
    else:place();q.chmod(0o640)
    old=q.lstat();run(9,preexec=AI.reject(257,trap=True));assert q.lstat()==old;clear()
   ok('missing distinguished; symlink FIFO directory hardlink and unsafe mode refused before open')
   for bad in ('','../event','a/b','a'*65,'.','..','-first'):run(1,stored_name=bad)
   for fd in (None,bfd,afd):inspect(exe,bfd,afd,fd,n,tok,st,q,raw,1)
   o.chmod(0o770)
   try:run(1)
   finally:o.chmod(0o700)
   ok('canonical filename and third independent safe directory authority')
   place()
   for nr in (257,262,17):run(3,preexec=AI.reject(nr))
   run(3,preexec=AI.reject(1,16,1));clear()
   ok('actual openat stat pread and report write faults fail closed')
   place();old=meta(q);h=barrier()
   try:h.next();h.finish(0,want(q,raw,st));assert h.observed==[0,0],h.observed;assert meta(q)==old
   finally:h.close();clear()
   ok('two exact actual preads, held/named metadata checks and O_NOATIME')
   for mutation in ('samebytes','symlink','fifo','missing'):
    place();h=barrier(257)
    try:
     q.rename(o/'old')
     if mutation=='samebytes':place()
     elif mutation=='symlink':q.symlink_to(o/'old')
     elif mutation=='fifo':os.mkfifo(q,0o600)
     h.finish(8,b'');assert (o/'old').read_bytes()==raw
    finally:h.close();clear()
   ok('replacement after named preflight before no-follow open refused')
   for stage in (0,1):
    for mutation in ('bytes','samebytes','mode','mtime','atime','hardlink','symlink','missing'):
     place();h=barrier()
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
      h.finish(8,b'')
     finally:h.close();clear()
   ok('actual concurrent data identity permissions timestamps link-count and removal mutations at both reads refused')
   place();h=barrier();moved=o.with_name('moved')
   try:
    o.rename(moved);o.mkdir(mode=0o700);h.finish(0,want(moved/'event',raw,st));assert not list(o.iterdir())
   finally:h.close();o.rmdir();moved.rename(o);clear()
   ok('held storage directory rename preserves authority; replacement path untouched')
   place();h=barrier()
   try:o.chmod(0o770);h.finish(8,b'')
   finally:h.close();o.chmod(0o700);clear()
   ok('concurrent storage directory permission change refused')
   for directory in (d,a):
    place();h=barrier()
    try:h.next();directory.chmod(0o770);h.finish(13,b'')
    finally:h.close();directory.chmod(0o700);clear()
   ok('both original recovery authorities rechecked after second stored read')
   place();(d/n).unlink();(a/n).unlink()
   for nr in (74,73,57,265,263,91,322):run(preexec=AI.reject(nr,trap=True))
   clear();ok('no target recovery, fsync flock fork link unlink chmod or exec of another image')
   p=o/('x'*64);AJ.place(p,raw);inspect(exe,bfd,afd,ofd,n,tok,st,p,raw);clear()
   ok('maximum length stored basename')
  finally:os.close(bfd);os.close(afd);os.close(ofd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
