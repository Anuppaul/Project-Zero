"""Independent guarded stored supervised envelope resync oracle and actual barriers."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,resource,importlib.util,hashlib,fcntl,signal,tempfile,time,json,stat
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('stored_oracle',ROOT/'r28bc/test.py')
BC=importlib.util.module_from_spec(spec);spec.loader.exec_module(BC)
BB,BA,AZ,AY,AX,AW,AU,AV,AT,H,P,AI,AJ,AK,AN,AO,plan,produce,intent,publisher,pub=BC.BB,BC.BA,BC.AZ,BC.AY,BC.AX,BC.AW,BC.AU,BC.AV,BC.AT,BC.H,BC.P,BC.AI,BC.AJ,BC.AK,BC.AN,BC.AO,BC.plan,BC.produce,BC.intent,BC.publisher,BC.pub
inspector=ROOT/'r28bc/fixtures/stored-supervised-resync-inspect.elf'
def want(q,raw,st,name=None,meta=None):
 d=json.loads(BC.want(q,raw,st,name,meta));d.pop('inspection')
 return json.dumps(dict(resync='stored-supervised-resynced',sync_attempted=2,sync_completed=2,sync_checked=2,**d),separators=(',',':')).encode()+b'\n'
def arguments(args,st,q,raw,name=None,digest=None,device=None,inode=None):
 s=q.stat() if q.exists() and not q.is_symlink() else None
 return [*args,str(st),q.name if name is None else name,raw[-32:].hex() if digest is None else digest,str(s.st_dev if s else 0) if device is None else str(device),str(s.st_ino if s else 0) if inode is None else str(inode)]
def run(exe,bfd,afd,ofd,pfd,args,st,q,raw,code=0,name=None,digest=None,device=None,inode=None,**kw):
 ar=arguments(args,st,q,raw,name,digest,device,inode)
 actual,out=BB.observed(exe,ar,bfd,afd,ofd,pfd,**kw)
 assert actual==code<<8,(actual,code,ar,out)
 assert out==(want(q,raw,int(st),name) if code in (0,10) else b''),(out,code)
 return out
def outcome(exe,bfd,afd,ofd,n,tok,st,q,raw,code=0):
 ar=AW.args(n,tok,st,q,raw);seen,receipt=BA.actual(bfd,afd,ofd,ar,10 if code else 0,code)
 p=q.parent.with_name('supervised');p.mkdir(mode=0o700,exist_ok=True);fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
 try:
  BB.run(pub,bfd,afd,ofd,fd,ar,seen,receipt,10 if code else 0,q.name)
  target=p/q.name;before=AV.meta(target)
  observed=json.loads(BC.inspect(inspector,bfd,afd,ofd,fd,ar,seen,target,receipt,10 if code else 0))
  out=run(exe,bfd,afd,ofd,fd,ar,seen,target,receipt,10 if code else 0,digest=observed['envelope']['supervised_body_sha256'],device=observed['stored_device'],inode=observed['stored_inode']);assert AV.meta(target)==before
  return out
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
  def v(r=raw,s=st,ar=args,c=0,**kw):return run(exe,bfd,afd,ofd,pfd,ar,s,dest,r,c,**kw)
  def clear():
   for x in p.iterdir():
    if x.is_dir() and not x.is_symlink():x.rmdir()
    else:x.unlink()
  def place(r=raw):AJ.place(dest,r)
  def barrier(nr=74):return BB.Barrier(exe,arguments(args,st,dest,raw),bfd,afd,ofd,pfd,b'',nr)
  def no_sync(r=raw,**kw):return v(r,preexec=AI.reject(74,trap=True),**kw)
  BB.run(pub,bfd,afd,ofd,pfd,args,st,raw);before=AV.meta(dest)
  observed=json.loads(BC.inspect(inspector,bfd,afd,ofd,pfd,args,st,dest,raw))
  exp=dict(digest=observed['envelope']['supervised_body_sha256'],device=observed['stored_device'],inode=observed['stored_inode'])
  assert v(**exp)==v(**exp);assert AV.meta(dest)==before;clear()
  ok('actual published and independently inspected envelope resynced twice, exact report and unchanged metadata')
  # Prior publication failed after atomic link: both remaining outcomes can be freshly resynced.
  for stage in range(3):
   h=BB.Barrier(pub,[*args,str(st),'event'],bfd,afd,ofd,pfd,raw,74)
   try:
    for _ in range(stage):h.next()
    h.fail(3 if stage==0 else 8)
    if stage:
     observed=json.loads(BC.inspect(inspector,bfd,afd,ofd,pfd,args,st,dest,raw));v(digest=observed['envelope']['supervised_body_sha256'],device=observed['stored_device'],inode=observed['stored_inode'])
    else:no_sync(c=7)
   finally:h.close();clear()
  ok('actual prior prelink absence and two postlink uncertainty cases resolved only by fresh admitted checks')
  place();old=dest.stat()
  for i in (0,31,63):
   h=raw[-32:].hex();no_sync(c=13,digest=h[:i]+('0' if h[i]!='0' else '1')+h[i+1:])
  no_sync(c=13,device=old.st_dev^1);no_sync(c=13,inode=old.st_ino^1)
  dest.rename(p/'old');place();no_sync(c=13,device=old.st_dev,inode=old.st_ino);clear()
  ok('wrong expected digest or identity and stale same-byte replacement refused before any sync')
  place()
  for bad in ('','0'*63,'0'*65,'A'*64,'g'*64):no_sync(c=1,digest=bad)
  for bad in ('','00','01','-1','+1','1x','18446744073709551616','9999999999999999999999999999999'):
   no_sync(c=1,device=bad);no_sync(c=1,inode=bad)
  for value in ('0','18446744073709551615','9223372036854775808'):no_sync(c=13,inode=value)
  clear();ok('canonical expected digest and unsigned 64-bit identity validation')
  for i in range(len(raw)):
   r=bytearray(raw);r[i]^=1;place(bytes(r));no_sync(bytes(r),c=9)
  clear();ok('all actual stored envelope byte corruption positions refused before sync')
  for i in range(len(raw)):place(raw[:i]);no_sync(raw[:i],c=9,digest=raw[-32:].hex())
  for r in (raw+b'x',raw*2,b'x'*1489):place(r);no_sync(r,c=9)
  clear();ok('all truncations, trailing and oversized data refused before sync')
  for off in (0,8,12,16,20,24,28,32,95,96,432):
   r=BA.edit(raw,off,bytes([raw[off]^1]));place(r);no_sync(r,c=9)
  place()
  for idx,val in enumerate(('other','0'*64,'2560','other','0'*64,str(int(args[5])^1),str(int(args[6])^1))):
   ar=list(args);ar[idx]=val;no_sync(ar=ar,c=13)
  no_sync(s=9,c=13);clear();ok('rehashed inconsistent data and wrong historical context refused before sync')
  no_sync(c=7)
  for kind in ('symlink','fifo','directory','hardlink','mode'):
   if kind=='symlink':dest.symlink_to(q)
   elif kind=='fifo':os.mkfifo(dest,0o600)
   elif kind=='directory':dest.mkdir(mode=0o700)
   elif kind=='hardlink':place();os.link(dest,p/'other')
   else:place();dest.chmod(0o640)
   old=dest.lstat();no_sync(c=9);assert dest.lstat()==old;clear()
  ok('initial absent and unsafe stored file shapes refused without sync')
  place()
  for bad in ('','../event','a/b','a'*65,'.','..','-first'):no_sync(c=1,name=bad)
  for fd in (None,bfd,afd,ofd):run(exe,bfd,afd,ofd,fd,args,st,dest,raw,1)
  p.chmod(0o770)
  try:no_sync(c=1)
  finally:p.chmod(0o700)
  clear();ok('canonical publication name and four distinct safe owner directories required')
  place();before=AV.meta(dest)
  for nr in (257,262,17,436,13):v(c=3,preexec=AI.reject(nr))
  assert AV.meta(dest)==before;clear()
  ok('actual pre-sync I/O and setup failure leaves evidence untouched')
  place();before=AV.meta(dest);h=barrier()
  try:h.next();h.finish(0,want(dest,raw,st));assert h.observed==[0,7],h.observed;assert AV.meta(dest)==before
  finally:h.close();clear()
  ok('actual ordered fsync of admitted held file then fourth directory')
  for stage in (0,1):
   place();before=AV.meta(dest);h=barrier()
   try:
    if stage:h.next()
    h.fail(8);assert AV.meta(dest)==before
   finally:h.close();clear()
  ok('actual both fsync errors return uncertainty without success')
  for index in (2,3):
   place();before=AV.meta(dest);h=barrier(17)
   try:
    for _ in range(index):h.next()
    h.fail(8);assert AV.meta(dest)==before
   finally:h.close();clear()
  ok('actual both post-sync reread faults return uncertainty')
  place();h=barrier(17)
  try:h.next();dest.write_bytes(bytes([raw[0]^1])+raw[1:]);h.finish(8,b'');assert h.observed==[0,0]
  finally:h.close();clear()
  ok('mutation at second pre-sync read fails closed')
  for stage in (0,1):
   for mutation in ('bytes','samebytes','mode','mtime','atime','hardlink','symlink','missing'):
    place();h=barrier()
    try:
     if stage:h.next()
     if mutation=='bytes':dest.write_bytes(bytes([raw[0]^1])+raw[1:])
     elif mutation=='samebytes':dest.rename(p/'old');place()
     elif mutation=='mode':dest.chmod(0o640)
     elif mutation=='mtime':s=dest.stat();os.utime(dest,ns=(s.st_atime_ns,s.st_mtime_ns+1000000))
     elif mutation=='atime':s=dest.stat();os.utime(dest,ns=(s.st_atime_ns+1000000,s.st_mtime_ns))
     elif mutation=='hardlink':os.link(dest,p/'other')
     elif mutation=='symlink':dest.rename(p/'old');dest.symlink_to('old')
     else:dest.unlink()
     h.finish(8,b'');assert len(h.observed)==stage+1
    finally:h.close();clear()
  ok('all eight byte, metadata and namespace mutation classes at both sync barriers detected')
  for directory in (d,a,o,p):
   for stage in (0,1):
    place();h=barrier()
    try:
     if stage:h.next()
     directory.chmod(0o770);h.finish(8,b'');assert len(h.observed)==stage+1
    finally:h.close();directory.chmod(0o700);clear()
  ok('all four directory authority mutations at both sync stages return uncertainty')
  for stage in (0,1):
   place();before=AV.meta(dest);h=barrier()
   try:
    if stage:h.next()
    h.crash();assert os.read(h.rd,65536)==b'';assert AV.meta(dest)==before;v()
   finally:h.close();clear()
  ok('actual SIGKILL at both sync boundaries no report, fresh retry checked')
  place();h=barrier();moved=p.with_name('moved');expected=want(dest,raw,st)
  try:p.rename(moved);p.mkdir(mode=0o700);h.finish(0,expected);assert not list(p.iterdir())
  finally:h.close();p.rmdir();moved.rename(p);clear()
  ok('held publication directory rename preserves admitted inode identity')
  place();before=AV.meta(dest);v(c=14,preexec=AI.reject(1,16,1));assert AV.meta(dest)==before;clear()
  ok('final report delivery failure distinct from successful resync checks')
  place();h=barrier(60)
  try:assert os.read(h.rd,65536)==want(dest,raw,st);h.crash()
  finally:h.close();clear()
  ok('complete report followed by actual SIGKILL is not normal resync exit')
  for status,ph in [(3,AT.AQ.ZERO),(9,AT.AQ.ZERO),(12,AT.AQ.ZERO),(13,AT.AQ.ZERO),(8,(1,4,4,4,0))]:
   pkt=AT.AS.expected(bfd,afd,n,tok,status,ph);q.unlink();AU.publish(publisher,bfd,afd,ofd,n,tok,2560,pkt,code=10);ar=AW.args(n,tok,2560,q,pkt);s,r=BA.actual(bfd,afd,ofd,ar,10,10);BB.run(pub,bfd,afd,ofd,pfd,ar,s,r,10);before=AV.meta(dest);v(r,s,ar,10);assert AV.meta(dest)==before;clear()
  ok('all five actual supervised non-success publications resynced with exit 10')
  ar=['a'*64,'f'*64,'65535','b'*64,'f'*64,str(2**64-1),str(2**64-1)];s,r=BA.actual(bfd,afd,ofd,ar,10,7);BB.run(pub,bfd,afd,ofd,pfd,ar,s,r,10,'z'*64);run(exe,bfd,afd,ofd,pfd,ar,s,p/('z'*64),r,10);clear()
  ok('maximum publication name and historical context widths')
  (d/n).unlink();(a/n).unlink();q.unlink();place()
  for nr in (57,263,82,73,322,265,91):v(preexec=AI.reject(nr,trap=True))
  clear();ok('no target recovery, subprocess, unlink, rename, lease, link or chmod')
  os.close(bfd);os.close(afd);os.close(ofd);os.close(pfd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
