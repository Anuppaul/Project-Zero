"""Independent read-only stored supervised envelope oracle and real races."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,resource,importlib.util,hashlib,fcntl,signal,tempfile,time,json,stat
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('publisher_oracle',ROOT/'r28bb/test.py')
BB=importlib.util.module_from_spec(spec);spec.loader.exec_module(BB)
BA,AZ,AY,AX,AW,AU,AV,AT,H,P,AI,AJ,AK,AN,AO,plan,produce,intent,publisher=BB.BA,BB.AZ,BB.AY,BB.AX,BB.AW,BB.AU,BB.AV,BB.AT,BB.H,BB.P,BB.AI,BB.AJ,BB.AK,BB.AN,BB.AO,BB.plan,BB.produce,BB.intent,BB.publisher
pub=ROOT/'r28bb/fixtures/supervised-resync-publish.elf'
def want(q,raw,st,name=None,meta=None):
 s=q.stat() if meta is None else meta
 return json.dumps(dict(inspection='stored-supervised-resync-consistent',stored_name=q.name if name is None else name,stored_device=s.st_dev,stored_inode=s.st_ino,stored_bytes=len(raw),envelope=json.loads(BA.want(raw,st))),separators=(',',':')).encode()+b'\n'
def inspect(exe,bfd,afd,ofd,pfd,args,st,q,raw,code=0,name=None,**kw):
 actual,out=BB.observed(exe,[*args,str(st),q.name if name is None else name],bfd,afd,ofd,pfd,**kw)
 assert actual==code<<8,(actual,code,args,out)
 assert out==(want(q,raw,int(st),name) if code in (0,10) else b''),(out,code)
 return out
def outcome(exe,bfd,afd,ofd,n,tok,st,q,raw,code=0):
 ar=AW.args(n,tok,st,q,raw);seen,receipt=BA.actual(bfd,afd,ofd,ar,10 if code else 0,code)
 p=q.parent.with_name('supervised');p.mkdir(mode=0o700,exist_ok=True);fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
 try:
  BB.run(pub,bfd,afd,ofd,fd,ar,seen,receipt,10 if code else 0,q.name)
  target=p/q.name;before=AV.meta(target);out=inspect(exe,bfd,afd,ofd,fd,ar,seen,target,receipt,10 if code else 0);assert AV.meta(target)==before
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
  def v(r=raw,s=st,ar=args,c=0,name=None,**kw):return inspect(exe,bfd,afd,ofd,pfd,ar,s,dest,r,c,name,**kw)
  def clear():
   for x in p.iterdir():
    if x.is_dir() and not x.is_symlink():x.rmdir()
    else:x.unlink()
  def place(r=raw):AJ.place(dest,r)
  def barrier(nr=17):return BB.Barrier(exe,[*args,str(st),'event'],bfd,afd,ofd,pfd,b'',nr)
  BB.run(pub,bfd,afd,ofd,pfd,args,st,raw);before=AV.meta(dest);result=v();assert result==v();assert AV.meta(dest)==before;clear()
  ok('actual native publication independently inspected with exact identity, byte length and unchanged metadata')
  for i in range(len(raw)):
   r=bytearray(raw);r[i]^=1;place(bytes(r));v(bytes(r),c=9)
  clear();ok('all actual stored envelope byte corruption positions refused')
  for i in range(len(raw)):place(raw[:i]);v(raw[:i],c=9)
  for r in (raw+b'x',raw*2,b'x'*1489):place(r);v(r,c=9)
  clear();ok('all truncations and trailing or oversized stored data refused')
  for off in (0,8,12,16,20,24,28,32,95,96,432):
   r=BA.edit(raw,off,bytes([raw[off]^1]));place(r);v(r,c=9)
  place()
  for idx,val in enumerate(('other','0'*64,'2560','other','0'*64,str(int(args[5])^1),str(int(args[6])^1))):
   ar=list(args);ar[idx]=val;v(ar=ar,c=13)
  v(s=9,c=13);clear();ok('rehash attacks and every expected context mismatch refused')
  for bad in ('','../event','a/b','a'*65,'.','..','-first'):v(c=1,name=bad,preexec=AI.reject(257,trap=True))
  for fd in (None,bfd,afd,ofd):inspect(exe,bfd,afd,ofd,fd,args,st,dest,raw,1)
  p.chmod(0o770)
  try:v(c=1)
  finally:p.chmod(0o700)
  ok('four distinct safe owner directories and strict basename required before lookup')
  v(c=7)
  for kind in ('symlink','fifo','directory','hardlink','mode'):
   if kind=='symlink':dest.symlink_to(q)
   elif kind=='fifo':os.mkfifo(dest,0o600)
   elif kind=='directory':dest.mkdir(mode=0o700)
   elif kind=='hardlink':place();os.link(dest,p/'other')
   else:place();dest.chmod(0o640)
   old=dest.lstat();v(c=9,preexec=AI.reject(257,trap=True));assert dest.lstat()==old;clear()
  ok('missing or initial unsafe shapes refused before open')
  place();before=AV.meta(dest)
  for nr in (257,262,17,1,436,13):v(c=3,preexec=AI.reject(nr))
  assert AV.meta(dest)==before;clear()
  ok('actual open, stat, pread, output and setup failures fail closed without file mutation')
  place();before=AV.meta(dest);h=barrier()
  try:h.finish(0,want(dest,raw,st));assert h.observed==[0,0],h.observed;assert AV.meta(dest)==before
  finally:h.close();clear()
  ok('actual two guarded pread observations and no atime mutation')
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
     h.finish(8,b'')
    finally:h.close();clear()
  ok('all eight byte, metadata and namespace mutations at both read barriers detected')
  for directory in (d,a,o,p):
   for stage in (0,1):
    place();h=barrier()
    try:
     if stage:h.next()
     directory.chmod(0o770);h.finish(8,b'')
    finally:h.close();directory.chmod(0o700);clear()
  ok('all four directory authority mutations at both read boundaries detected')
  for kind in ('samebytes','symlink','fifo','absent'):
   place();h=barrier(257)
   try:
    dest.rename(p/'old')
    if kind=='samebytes':place()
    elif kind=='symlink':dest.symlink_to('old')
    elif kind=='fifo':os.mkfifo(dest,0o600)
    h.finish(8,b'')
   finally:h.close();clear()
  ok('actual preflight/open replacement races fail closed')
  place();h=barrier();moved=p.with_name('moved');expected=want(dest,raw,st)
  try:p.rename(moved);p.mkdir(mode=0o700);h.finish(0,expected);assert not list(p.iterdir())
  finally:h.close();p.rmdir();moved.rename(p);clear()
  ok('held store directory rename preserves exact observed identity')
  place();old=dest.stat();dest.rename(p/'old');place();new=dest.stat();assert old.st_ino!=new.st_ino;assert json.loads(v())['stored_inode']==new.st_ino;clear()
  ok('same-byte replacement before inspection reports newly observed identity, not historical provenance')
  for stage in (0,1):
   place();before=AV.meta(dest);h=barrier()
   try:
    if stage:h.next()
    h.crash();assert os.read(h.rd,65536)==b'';assert AV.meta(dest)==before
   finally:h.close();clear()
  ok('actual SIGKILL at either read boundary leaves metadata unchanged')
  place();h=barrier(60)
  try:assert os.read(h.rd,65536)==want(dest,raw,st);h.crash()
  finally:h.close();clear()
  ok('complete report followed by actual SIGKILL is not normal inspector exit')
  for status,ph in [(3,AT.AQ.ZERO),(9,AT.AQ.ZERO),(12,AT.AQ.ZERO),(13,AT.AQ.ZERO),(8,(1,4,4,4,0))]:
   pkt=AT.AS.expected(bfd,afd,n,tok,status,ph);q.unlink();AU.publish(publisher,bfd,afd,ofd,n,tok,2560,pkt,code=10);ar=AW.args(n,tok,2560,q,pkt);s,r=BA.actual(bfd,afd,ofd,ar,10,10);BB.run(pub,bfd,afd,ofd,pfd,ar,s,r,10);before=AV.meta(dest);v(r,s,ar,10);assert AV.meta(dest)==before;clear()
  ok('all five actual supervised historical non-success publications independently inspected')
  ar=['a'*64,'f'*64,'65535','b'*64,'f'*64,str(2**64-1),str(2**64-1)];s,r=BA.actual(bfd,afd,ofd,ar,10,7);BB.run(pub,bfd,afd,ofd,pfd,ar,s,r,10,'z'*64);inspect(exe,bfd,afd,ofd,pfd,ar,s,p/('z'*64),r,10);clear()
  ok('maximum publication name and context widths correctly reported')
  (d/n).unlink();(a/n).unlink();q.unlink();place()
  for nr in (74,57,263,82,73,322,265,91):v(preexec=AI.reject(nr,trap=True))
  clear();ok('no target recovery, sync, subprocess, unlink, rename, lease, link or chmod')
  os.close(bfd);os.close(afd);os.close(ofd);os.close(pfd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
