"""Independent expected reports, C parity, real interrupted KQ/KR integration."""
import csv,fcntl,os,pathlib,shutil,signal,stat,struct,subprocess as sp,sys,tempfile,time
from catalog import *
from layout import layout
NATIVE=R/'recover-native';INSTALL=ROOT/'r23kq/kit-install-native'
COMP,PLAIN,DIRS,FILES=bundle()
def invoke(p,exe,args,data=b'',fd=None,stdout=sp.PIPE,pre=None):
 own=fd is None;fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY) if own else fd;dummy=None
 try:
  try:os.fstat(3)
  except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  def setup():
   os.dup2(fd,3,inheritable=True)
   if pre:pre()
  return sp.run([exe,*args],input=data,stdout=stdout,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=setup,env={'PATH':''},timeout=35)
 finally:
  if own:os.close(fd)
  if dummy is not None:os.close(dummy)
def check(r,want):
 assert (r.returncode,r.stdout,r.stderr)==(0 if want else 1,want,b''),(r,want)
def snap(p):
 result={}
 for q in p.rglob('*'):
  s=q.lstat();typ=stat.S_IFMT(s.st_mode)
  result[str(q.relative_to(p))]=(s.st_mode,s.st_uid,s.st_ino,s.st_nlink,s.st_mtime_ns,q.read_bytes() if typ==stat.S_IFREG else os.readlink(q) if typ==stat.S_IFLNK else None)
 return result
def exact(p):
 p.mkdir(mode=0o700)
 for d in DIRS[1:]:(p/d).mkdir(mode=0o700)
 for n,(off,size,mode,d) in FILES.items():q=p/n;q.write_bytes(PLAIN[off:off+size]);q.chmod(mode)
def token(p):
 s=p.lstat();return struct.pack('<QQ',s.st_dev,s.st_ino)
def report(p,states):
 assert len(states)==5
 b=bytearray(MAGIC)
 for n,st in zip(NAMES,states):
  q=p/n
  if not st:assert not q.exists() and not q.is_symlink();b.extend(bytes(32))
  else:
   s=q.lstat();b.extend(struct.pack('<IIQQII',st,0,s.st_dev,s.st_ino,s.st_mode,s.st_uid))
 return bytes(b)
def ack(mode,i):return (('RETAINED ' if mode=='retain' else 'RESTORED ')+str(i)+'\n').encode()
def clear(p):
 for q in p.iterdir():
  if q.is_dir() and not q.is_symlink():shutil.rmtree(q)
  else:q.unlink()
def stopped(p,e,args,data,action):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
 try:
  try:os.fstat(3)
  except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as output:
   inp.write(data);inp.seek(0)
   child=sp.Popen([e,*args],stdin=inp,stdout=output,stderr=sp.DEVNULL,pass_fds=tuple({fd,3}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
   try:
    end=time.monotonic()+10;pid=0;st=0
    while time.monotonic()<end:
     pid,st=os.waitpid(child.pid,os.WUNTRACED|os.WNOHANG)
     if pid:break
     time.sleep(.005)
    assert pid and os.WIFSTOPPED(st),(args,st)
    check(invoke(p,NATIVE,['inventory']),b'')
    resume=action()
    if resume:
     child.send_signal(signal.SIGCONT);assert child.wait(timeout=10)==1
    else:child.kill();child.wait(timeout=10)
    output.seek(0);assert output.read()==b''
   finally:
    if child.returncode is None:child.kill();child.wait(timeout=5)
 finally:
  os.close(fd)
  if dummy is not None:os.close(dummy)
def main(out,base):
 rows=[];exes=[NATIVE,base/'recover-c-O0',base/'recover-c-O3']
 def record(label,impl='native + C O0 + C O3'):rows.append((label,'pass',impl))
 def parity(p,label,args,want=b'',data=b'',fd=None):
  before=snap(p)
  for e in exes:check(invoke(p,e,args,data,fd),want);assert snap(p)==before,label
  record(label)
 def inventory(p,label,states):parity(p,label,['inventory'],report(p,states))
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td);p=t/'parent';p.mkdir(mode=0o700);s=p/STAGE
  inventory(p,'empty namespace',[0]*5)
  for args in ([],['bad'],['retain-3'],['restore-00'],['inventory','extra']):parity(p,'bad argv '+repr(args),args)
  for i in range(3):
   parity(p,'missing retain '+str(i),['retain-'+str(i)],data=bytes(16));parity(p,'missing restore '+str(i),['restore-'+str(i)],data=bytes(16))
  for e in exes:
   for i in range(3):
    for complete in (False,True):
     if complete:exact(s)
     else:s.mkdir(mode=0o700);(s/'residue').write_bytes(b'PARTIAL')
     tok=token(s);before=snap(s);ino=s.stat().st_ino
     check(invoke(p,e,['retain-'+str(i)],tok),ack('retain',i));q=p/NAMES[2+i];assert q.stat().st_ino==ino and snap(q)==before and not s.exists()
     states=[0]*5;states[2+i]=1 if complete else 2;check(invoke(p,e,['inventory']),report(p,states))
     if complete:
      check(invoke(p,e,['restore-'+str(i)],tok),ack('restore',i));assert s.stat().st_ino==ino and snap(s)==before and not q.exists()
     else:check(invoke(p,e,['restore-'+str(i)],tok),b'');assert snap(q)==before
     clear(p);record('retain/restore slot '+str(i)+' exact='+str(complete),e.name)
  # Every fixed name, all supported root categories. Unknown names never traversed.
  for i,n in enumerate(NAMES):
   q=p/n
   for kind in ('exact','partial','file','symlink','fifo','wrong-mode'):
    if kind=='exact':exact(q);st=1
    elif kind=='partial':q.mkdir(mode=0o700);st=2
    elif kind=='file':q.write_bytes(b'KEEP');st=3
    elif kind=='symlink':q.symlink_to(t/'outside');st=3
    elif kind=='fifo':os.mkfifo(q);st=3
    else:q.mkdir(mode=0o755);st=3
    states=[0]*5;states[i]=st;inventory(p,n+' '+kind,states);clear(p)
  (p/'unrelated').symlink_to(t/'outside');inventory(p,'unrelated entry ignored',[0]*5);clear(p)
  exact(s);tok=token(s)
  for idx,bad in enumerate((b'',tok[:-1],tok+b'x',bytes(16),bytes([tok[0]^1])+tok[1:])):parity(p,'invalid guard '+str(idx),['retain-0'],data=bad)
  other=t/'different';other.mkdir(mode=0o700);assert token(other)!=tok
  parity(p,'guard from different existing root',['retain-0'],data=token(other))
  fd=os.open(p,os.O_PATH|os.O_DIRECTORY)
  try:parity(p,'O_PATH authority',['inventory'],report(p,[1,0,0,0,0]),fd=fd)
  finally:os.close(fd)
  from decode import decode
  b=report(p,[1,0,0,0,0]);assert decode(b)[0]['guard']==tok.hex() and decode(b)[1]['guard'] is None
  record('external decoder exact guard','external decoder')
  for idx,invalid in enumerate((b[:-1],b+b'X',b'X'+b[1:],b[:8]+bytes([4])+b[9:],b[:12]+bytes([1])+b[13:])):
   try:decode(invalid)
   except ValueError:record('external decoder refusal '+str(idx),'external decoder')
   else:raise AssertionError('invalid report accepted')
  # Each member checked for corruption, missing, metadata and links, including verifier itself.
  for n in FILES:
   q=s/n;b=q.read_bytes();m=stat.S_IMODE(q.stat().st_mode)
   for kind in ('content','size','mode','missing','symlink','hardlink'):
    if kind=='content':q.write_bytes(bytes([b[0]^1])+b[1:])
    elif kind=='size':q.write_bytes(b+b'X')
    elif kind=='mode':q.chmod(m^0o100)
    elif kind=='missing':q.unlink()
    elif kind=='symlink':q.unlink();q.symlink_to(t/'outside')
    else:os.link(q,t/'hardlink')
    inventory(p,n+' '+kind,[2,0,0,0,0])
    if kind=='hardlink':(t/'hardlink').unlink()
    else:
     if q.is_symlink():q.unlink()
     q.write_bytes(b);q.chmod(m)
  for n in DIRS:
   q=s/n
   if n:q.chmod(0o755);inventory(p,'bad directory mode '+n,[2,0,0,0,0]);q.chmod(0o700)
   x=q/'unlisted';x.write_bytes(b'X');inventory(p,'unlisted '+n,[2,0,0,0,0]);x.unlink()
  for i in range(3):
   q=p/NAMES[2+i];q.mkdir(mode=0o700);parity(p,'occupied slot '+str(i),['retain-'+str(i)],data=tok)
  inventory(p,'all slots exhausted',[1,0,2,2,2]);clear(p);exact(s);tok=token(s)
  for kind in ('exact','partial','unsafe'):
   q=p/DEST
   if kind=='exact':exact(q)
   elif kind=='partial':q.mkdir(mode=0o700)
   else:q.write_bytes(b'KEEP')
   parity(p,'final blocks retain '+kind,['retain-0'],data=tok)
   if q.is_dir():shutil.rmtree(q)
   else:q.unlink()
  q=p/NAMES[4];q.symlink_to(t/'outside');parity(p,'unsafe other slot blocks retain',['retain-0'],data=tok);q.unlink()
  q=p/NAMES[2];exact(q);parity(p,'existing stage blocks restore',['restore-0'],data=token(q));shutil.rmtree(s)
  for kind in ('bad-guard','final','unsafe','corrupt'):
   if kind=='bad-guard':data=bytes(16)
   elif kind=='final':exact(p/DEST);data=token(q)
   elif kind=='unsafe':(p/NAMES[3]).write_bytes(b'x');data=token(q)
   else:(q/'bin/verify-kit').write_bytes(b'bad');data=token(q)
   parity(p,'restore blocked '+kind,['restore-0'],data=data)
   if kind=='final':shutil.rmtree(p/DEST)
   if kind=='unsafe':(p/NAMES[3]).unlink()
  clear(p)
  p.chmod(0o755);parity(p,'wrong parent mode',['inventory']);p.chmod(0o700)
  fd=os.open('/dev/null',os.O_RDONLY)
  try:parity(p,'non-directory fd',['inventory'],fd=fd)
  finally:os.close(fd)
  fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);parity(p,'parent lock busy',['inventory'])
  finally:os.close(fd)
  for e in exes:
   exact(s);before=snap(s);tok=token(s)
   with open('/dev/full','wb') as f:
    assert invoke(p,e,['inventory'],stdout=f).returncode==1
    assert invoke(p,e,['retain-0'],tok,stdout=f).returncode==1
    q=p/NAMES[2];assert snap(q)==before
    assert invoke(p,e,['restore-0'],tok,stdout=f).returncode==1
    assert snap(s)==before
   clear(p);record('ack failure leaves transfer observable',e.name)
  # Stop actual KQ stage, kill, retain partial, restart KQ and publish explicitly.
  for phase in ('stage-created','file-1','file-7','files-complete','stage-synced'):
   e=t/'kq-probe';sp.run([sys.executable,ROOT/'r23kq/layout.py',e,phase],check=True,stdout=sp.DEVNULL)
   stopped(p,e,['stage'],COMP,lambda:False)
   st=1 if phase in ('files-complete','stage-synced') else 2
   inventory(p,'KQ interrupted '+phase,[st,0,0,0,0]);before=snap(s);tok=token(s)
   check(invoke(p,NATIVE,['retain-0'],tok),ack('retain',0));assert snap(p/NAMES[2])==before
   check(invoke(p,INSTALL,['stage'],COMP),('STAGED '+STAGE+'\n').encode())
   check(invoke(p,INSTALL,['publish']),('PUBLISHED '+DEST+'\n').encode())
   inventory(p,'KQ restart after retention '+phase,[0,1,st,0,0]);clear(p)
  # Real SIGSTOP/SIGKILL and late destination collision for both transfer directions.
  for mode in ('retain','restore'):
   src=s if mode=='retain' else p/NAMES[2];dst=p/NAMES[2] if mode=='retain' else s
   for phase in ('before-rename','after-rename','after-sync','fail-sync','late-collision'):
    exact(src);before=snap(src);tok=token(src);e=t/'probe';e.write_bytes(layout('before-rename' if phase=='late-collision' else phase));e.chmod(0o755)
    if phase=='fail-sync':check(invoke(p,e,[mode+'-0'],tok),b'')
    else:
     def action():
      if phase=='late-collision':dst.write_bytes(b'KEEP');return True
      return False
     stopped(p,e,[mode+'-0'],tok,action)
    if phase in ('before-rename','late-collision'):
     assert snap(src)==before
     if phase=='late-collision':assert dst.read_bytes()==b'KEEP'
     else:assert not dst.exists()
    else:assert snap(dst)==before and not src.exists()
    assert not (p/DEST).exists();clear(p);record(mode+' '+phase,'native probe')
 with open(out,'w',newline='') as f:w=csv.writer(f);w.writerow(['case','status','implementations']);w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
