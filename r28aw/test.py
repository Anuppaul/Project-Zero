"""Independent admitted evidence, expected identity and real resync barriers."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,fcntl,select,time,signal,tempfile,resource,importlib.util,stat,json
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('inspection_oracle',ROOT/'r28av/test.py')
AV=importlib.util.module_from_spec(spec);spec.loader.exec_module(AV)
AU,AT,H,P,AI,AJ,AK,AN,AO,plan,produce,intent=AV.AU,AV.AT,AV.H,AV.P,AV.AI,AV.AJ,AV.AK,AV.AN,AV.AO,AV.plan,AV.produce,AV.intent
publisher=AV.publisher;inspector=ROOT/'r28av/fixtures/envelope-inspect.elf'
def want(q,raw,st,name=None):
 s=q.stat()
 return json.dumps(dict(resync='stored-envelope-resynced',sync_attempted=2,sync_completed=2,sync_checked=2,stored_name=name or q.name,stored_device=s.st_dev,stored_inode=s.st_ino,stored_bytes=len(raw),envelope=json.loads(AT.want(raw,st))),separators=(',',':')).encode()+b'\n'
def args(n,tok,st,q,raw,digest=None,device=None,inode=None,name=None):
 s=q.stat() if q.exists() and not q.is_symlink() else None
 return [n,tok,str(st),q.name if name is None else name,raw[-32:].hex() if digest is None else digest,str(s.st_dev if s else 0) if device is None else str(device),str(s.st_ino if s else 0) if inode is None else str(inode)]
def resync(exe,bfd,afd,ofd,n,tok,st,q,raw,code=0,digest=None,device=None,inode=None,name=None,**kw):
 a=args(n,tok,st,q,raw,digest,device,inode,name)
 expected=want(q,raw,int(st),a[3]) if code in (0,10) else b''
 actual,out=AU.observed(exe,a,bfd,afd,ofd,**kw)
 assert actual==code<<8,(actual,code,out,a);assert out==expected,(out,expected)
 return out
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);o=Path(t)/'events';o.mkdir(mode=0o700);ofd=os.open(o,os.O_RDONLY|os.O_DIRECTORY);n='bundle';q=o/'event'
  b=H.expected([(1,0,0)],'summary');AJ.place(d/n,b);AJ.place(a/n,AK.record(d,n,b))
  tok=intent(bfd,afd,d,a,n);st,raw=produce(bfd,afd,n,tok)
  def run(code=0,packet=raw,status=st,**kw):return resync(exe,bfd,afd,ofd,n,tok,status,q,packet,code,**kw)
  def clear():
   for p in o.iterdir():
    if p.is_dir() and not p.is_symlink():p.rmdir()
    else:p.unlink()
  def place(packet=raw):AJ.place(q,packet)
  def barrier(nr=74):return AU.Barrier(exe,args(n,tok,st,q,raw),bfd,afd,ofd,b'',nr)
  def no_sync(code,packet=raw,status=st,**kw):return run(code,packet,status,preexec=AI.reject(74,trap=True),**kw)
  try:
   AU.publish(publisher,bfd,afd,ofd,n,tok,st,raw)
   # Independent real inspector provides expected device, inode and digest.
   observed=json.loads(AV.inspect(inspector,bfd,afd,ofd,n,tok,st,q,raw))
   expected=dict(digest=observed['envelope']['envelope_body_sha256'],device=observed['stored_device'],inode=observed['stored_inode'])
   before=AV.meta(q);run(**expected);assert AV.meta(q)==before;run(**expected);assert AV.meta(q)==before;clear()
   ok('actual published and independently inspected evidence resynced with exact metadata and repeat identity')
   for stage in (0,1,2):
    h=AU.Barrier(publisher,[n,tok,str(st),'event'],bfd,afd,ofd,raw,74)
    try:
     for _ in range(stage):h.next()
     h.fail(3 if stage==0 else 8)
     if stage==0:no_sync(7)
     else:
      observed=json.loads(AV.inspect(inspector,bfd,afd,ofd,n,tok,st,q,raw))
      before=AV.meta(q);run(digest=observed['envelope']['envelope_body_sha256'],device=observed['stored_device'],inode=observed['stored_inode']);assert AV.meta(q)==before
    finally:h.close();clear()
   ok('actual publisher prelink failure absent; postlink file and directory sync failures independently rescued')
   for status,ph in [(3,AT.AQ.ZERO),(9,AT.AQ.ZERO),(12,AT.AQ.ZERO),(13,AT.AQ.ZERO),(8,(1,4,4,4,0))]:
    pkt=AT.AS.expected(bfd,afd,n,tok,status,ph);AU.publish(publisher,bfd,afd,ofd,n,tok,2560,pkt,code=10);run(10,pkt,2560);clear()
   ok('all supported historical non-success outcomes resynced distinctly with exit 10')
   place();old=q.stat()
   for pos in (0,31,63):
    h=raw[-32:].hex();no_sync(13,digest=h[:pos]+('0' if h[pos]!='0' else '1')+h[pos+1:])
   no_sync(13,device=old.st_dev^1);no_sync(13,inode=old.st_ino^1)
   q.rename(o/'old');place();no_sync(13,device=old.st_dev,inode=old.st_ino);clear()
   ok('wrong expected digest or identity and same-byte inode substitution refused before fsync')
   place()
   for v in ('','0'*63,'0'*65,'A'*64,'g'*64):no_sync(1,digest=v)
   for v in ('','00','01','-1','+1','1x',' 1','18446744073709551616','99999999999999999999999999999999999999'):
    no_sync(1,device=v);no_sync(1,inode=v)
   for v in ('0','18446744073709551615','9223372036854775808'):no_sync(13,inode=v)
   clear();ok('strict lowercase digest and canonical full unsigned 64-bit decimal identities')
   for i in range(len(raw)):
    v=bytearray(raw);v[i]^=1;place(bytes(v));no_sync(9,bytes(v))
   clear();ok('all 619 stored corruption positions rejected before fsync')
   for i in range(len(raw)):place(raw[:i]);no_sync(9,raw[:i],digest=raw[-32:].hex())
   for v in (raw+b'x',raw*2,b'x'*849):place(v);no_sync(9,v)
   clear();ok('all 619 truncations and trailing/oversized data rejected before fsync')
   for off in (16,20,32,64,96,304,400):
    v=AT.edit(raw,off,bytes([raw[off]^1]));place(v);no_sync(9,v)
   place();no_sync(13,raw,2560);resync(exe,bfd,afd,ofd,n,'0'*64,st,q,raw,13,preexec=AI.reject(74,trap=True));clear()
   ok('rehashed inconsistent evidence and wrong historical context refused before fsync')
   no_sync(7)
   for kind in ('symlink','fifo','directory','hardlink','mode'):
    if kind=='symlink':q.symlink_to(d/n)
    elif kind=='fifo':os.mkfifo(q,0o600)
    elif kind=='directory':q.mkdir(mode=0o700)
    elif kind=='hardlink':place();os.link(q,o/'other')
    else:place();q.chmod(0o640)
    old=q.lstat();no_sync(9);assert q.lstat()==old;clear()
   ok('missing and unsafe shapes refused without new files or sync')
   place()
   for bad in ('','../event','a/b','a'*65,'.','..','-first'):no_sync(1,name=bad)
   for fd in (None,bfd,afd):resync(exe,bfd,afd,fd,n,tok,st,q,raw,1)
   o.chmod(0o770)
   try:no_sync(1)
   finally:o.chmod(0o700)
   clear();ok('canonical basename and distinct owner storage directory authority')
   place()
   for nr in (257,262,17):run(3,preexec=AI.reject(nr))
   clear();ok('actual initial I/O failure leaves evidence unchanged')
   place();before=AV.meta(q);h=barrier()
   try:
    h.next();h.finish(0,want(q,raw,st));assert h.observed==[0,6],h.observed;assert AV.meta(q)==before
   finally:h.close();clear()
   ok('actual held inode fsync then held directory fsync, exact original metadata retained')
   for stage in range(2):
    place();before=AV.meta(q);h=barrier()
    try:
     if stage:h.next()
     h.fail(8);assert AV.meta(q)==before
    finally:h.close();clear()
   ok('both actual fsync failures yield uncertainty and preserve evidence')
   for read_index in (2,3):
    place();before=AV.meta(q);h=barrier(17)
    try:
     for _ in range(read_index):h.next()
     h.fail(8);assert AV.meta(q)==before
    finally:h.close();clear()
   ok('actual reread I/O faults after each sync yield uncertainty')
   place();h=barrier(17)
   try:
    h.next();q.write_bytes(bytes([raw[0]^1])+raw[1:]);h.finish(8,b'')
    assert h.observed==[0,0]
   finally:h.close();clear()
   ok('actual pre-sync second-read mutation refused')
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
      h.finish(8,b'');assert len(h.observed)==stage+1
     finally:h.close();clear()
   ok('actual concurrent evidence mutations at both sync boundaries stop subsequent syncs')
   for directory in (d,a,o):
    for stage in (0,1):
     place();h=barrier()
     try:
      if stage:h.next()
      directory.chmod(0o770);h.finish(8,b'');assert len(h.observed)==stage+1
     finally:h.close();directory.chmod(0o700);clear()
   ok('all three explicit directory authorities rechecked after each fsync')
   for stage in (0,1):
    place();before=AV.meta(q);h=barrier()
    try:
     if stage:h.next()
     h.crash();assert os.read(h.rd,65536)==b'';assert AV.meta(q)==before;run()
    finally:h.close();clear()
   ok('SIGKILL at both sync boundaries leaves intact evidence for exact guarded retry')
   place();h=barrier();moved=o.with_name('moved')
   try:o.rename(moved);o.mkdir(mode=0o700);h.finish(0,want(moved/'event',raw,st));assert not list(o.iterdir())
   finally:h.close();o.rmdir();moved.rename(o);clear()
   ok('held storage directory authority survives rename; replacement path untouched')
   place();before=AV.meta(q);run(14,preexec=AI.reject(1,16,1));assert AV.meta(q)==before;clear()
   ok('report failure after completed sync sequence is distinct exit 14')
   place();(d/n).unlink();(a/n).unlink()
   for nr in (73,57,265,263,91,322):run(preexec=AI.reject(nr,trap=True))
   clear();ok('no target recovery, flock, fork, link, unlink, chmod or child exec')
   p=o/('x'*64);AJ.place(p,raw);resync(exe,bfd,afd,ofd,n,tok,st,p,raw);clear()
   ok('maximum stored basename accepted')
  finally:os.close(bfd);os.close(afd);os.close(ofd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
