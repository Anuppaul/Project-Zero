"""Independent acceptance for KU, frozen KH and C coordinators."""
import csv,fcntl,gzip,hashlib,io,os,pathlib,random,re,resource,shutil,signal,stat,subprocess as sp,sys,tarfile,tempfile,time
from layout import layout,R,ROOT,pinned
sys.path.insert(0,str(ROOT/'r23d'));from oracle import packet,check as oracle_check
PACK=packet();assert len(PACK)==59326 and hashlib.sha256(PACK).hexdigest()=='02a568c4761a3261a72f386b2c2c678f1c4fe2d849e9f396e666008422bd393b'
NATIVE=R/'stage-native';LEGACY=ROOT/'r23kh/stage-native';KT=ROOT/'r23kt/verify-profile-fd';NAME=re.compile(rb'\.pz-stage-[0-9a-f]{32}\n\Z')
with tarfile.open(fileobj=io.BytesIO(pinned('r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz',41012,'d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f')),mode='r:gz') as t:
 FILES={'profile/'+m.name:(t.extractfile(m).read(),m.mode) for m in t}
FILES['tools/verify-profile']=(pinned('r23b/verify-profile',4877,'467aa8a2784e2f769ce98f0af1f31524740b2cd83e75a44240a1d18fe923535d'),0o755)
FILES['tools/launch-static']=(pinned('r23c/launch-static',3065,'a64cd8b59d5227157433d0abc47a5c5fe5a9a8237779fbc1183f409acb2c719a'),0o755)
DIRS={'profile','tools','profile/bin','profile/data','profile/lib','profile/licenses','profile/reference','profile/tools'}
def tree(p,identity=False):
 result={}
 for q in p.rglob('*'):
  s=q.lstat();typ=stat.S_IFMT(s.st_mode)
  value=(s.st_mode,s.st_uid,s.st_nlink,q.read_bytes() if typ==stat.S_IFREG else os.readlink(q) if typ==stat.S_IFLNK else None)
  if identity:value+=(s.st_ino,s.st_mtime_ns)
  result[str(q.relative_to(p))]=value
 return result
def inspect(p):
 s=p.lstat();assert stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==0o700 and s.st_uid==os.geteuid()
 actual={str(q.relative_to(p)) for q in p.rglob('*')};assert actual==DIRS|set(FILES)
 for n in DIRS:
  q=p/n;s=q.lstat();assert s.st_mode==(stat.S_IFDIR|0o700) and s.st_uid==os.geteuid()
 for n,(b,m) in FILES.items():
  q=p/n;s=q.lstat();assert s.st_mode==(stat.S_IFREG|m) and s.st_uid==os.geteuid() and s.st_nlink==1 and q.read_bytes()==b
def invoke(p,exe=NATIVE,data=PACK,fd=None,stdout=sp.PIPE,pre=None,root=None,env=None,args=()):
 own=p is not None and fd is None;fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY) if own else fd;dummy=None
 try:
  if fd is not None:
   try:os.fstat(3)
   except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  def setup():
   if fd is not None:os.dup2(fd,3,inheritable=True)
   if pre:pre()
  cmd=[str(exe),*args]
  if root is not None:cmd=['/usr/bin/unshare','-Ur','/usr/sbin/chroot',str(root),*cmd]
  with tempfile.TemporaryFile() as f:
   f.write(data);f.seek(0)
   return sp.run(cmd,stdin=f,stdout=stdout,stderr=sp.PIPE,pass_fds=tuple({fd,3}) if fd is not None else (),preexec_fn=setup,env={'PATH':'','LC_ALL':'C'} if env is None else env,cwd='/tmp',timeout=30)
 finally:
  if own:os.close(fd)
  if dummy is not None:os.close(dummy)
def accept(p,r):
 assert r.returncode==0 and not r.stderr and NAME.fullmatch(r.stdout),(r.returncode,r.stdout,r.stderr)
 q=p/r.stdout.strip().decode();inspect(q);return q
def refuse(r):assert (r.returncode,r.stdout,r.stderr)==(1,b'',b''),(r.returncode,r.stdout,r.stderr)
def stop(p,exe,phase,action):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
 try:
  try:os.fstat(3)
  except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  with tempfile.TemporaryFile() as f:
   f.write(PACK);f.seek(0)
   child=sp.Popen([exe],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True),env={'PATH':''})
   try:
    deadline=time.monotonic()+10;pid=child.pid
    while time.monotonic()<deadline:
     if phase=='stop-verifier-child':
      stopped=[]
      for entry in pathlib.Path('/proc').iterdir():
       if not entry.name.isdecimal():continue
       try:status=dict(line.split(':',1) for line in (entry/'status').read_text().splitlines() if ':' in line)
       except (FileNotFoundError,ProcessLookupError,PermissionError):continue
       if status.get('PPid','').strip()==str(child.pid) and status.get('State','').strip().startswith('T'):stopped.append(int(entry.name))
      if stopped:pid=stopped[0];break
     else:
      if 'State:\tT' in pathlib.Path(f'/proc/{pid}/status').read_text():break
     assert child.poll() is None;time.sleep(.002)
    else:raise AssertionError('stop not reached '+phase)
    resume=action(child.pid,pid)
    if resume:os.kill(pid,signal.SIGCONT)
    else:child.kill()
    out,err=child.communicate(timeout=25);return sp.CompletedProcess([exe],child.returncode,out,err)
   finally:
    if child.poll() is None:child.kill();child.communicate(timeout=5)
 finally:
  os.close(fd)
  if dummy is not None:os.close(dummy)
def verify_child(q):
 fd=os.open(q/'profile',os.O_RDONLY|os.O_DIRECTORY);dummy=None
 try:
  try:os.fstat(3)
  except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  r=sp.run([KT],pass_fds=tuple({fd,3}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True),capture_output=True,env={'PATH':''});assert (r.returncode,r.stdout,r.stderr)==(0,b'',b'')
 finally:
  os.close(fd)
  if dummy is not None:os.close(dummy)
def main(out,base):
 rows=[];exes=[LEGACY,NATIVE,base/'stage-c-O0',base/'stage-c-O3'];rng=random.Random(23021)
 def impl(e):return 'frozen KH' if e==LEGACY else 'KU production' if e==NATIVE else e.name
 def rec(label,impl='KH + KU + C O0 + C O3'):rows.append((label,'pass',impl))
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td);p=t/'parent';p.mkdir(mode=0o700);(p/'sentinel').write_bytes(b'KEEP');old=p/('.pz-stage-'+'0'*32);old.mkdir(mode=0o700);(old/'keep').write_bytes(b'OLD');(p/'.pz-active').write_bytes(b'not authority')
  before=tree(p,True)
  def valid(label,e,data=PACK,**kw):
   q=accept(p,invoke(p,e,data,**kw));verify_child(q);shutil.rmtree(q);assert tree(p,True)==before,label;rec(label,impl(e))
  def rejected(label,data):
   assert not oracle_check(data),label
   for e in exes:refuse(invoke(p,e,data));assert tree(p,True)==before,label
   rec(label)
  for e in exes:
   for i in range(3):valid('valid signed stage '+str(i),e)
   for u in (0,0o777,0o022,0o077):valid('umask '+oct(u),e,pre=lambda:os.umask(u))
   fd=os.open(p,os.O_PATH|os.O_DIRECTORY)
   try:valid('O_PATH authority',e,fd=fd)
   finally:os.close(fd)
   # All implementations only write explicit stage. FD3 absent/regular rejected.
   refuse(invoke(None,e));rec('missing FD3',impl(e))
   fd=os.open('/dev/null',os.O_RDONLY)
   try:refuse(invoke(p,e,fd=fd))
   finally:os.close(fd)
   rec('regular FD3',impl(e))
   for badmode in (0o755,0o500,0o777):
    p.chmod(badmode);refuse(invoke(p,e));p.chmod(0o700);assert tree(p,True)==before;rec('bad parent mode '+oct(badmode),impl(e))
   with open('/dev/full','wb') as f:r=invoke(p,e,stdout=f);assert r.returncode==1 and not r.stderr and tree(p,True)==before;rec('ENOSPC output',impl(e))
   rd,wr=os.pipe();os.close(rd)
   try:r=invoke(p,e,stdout=wr);assert r.returncode==1 and not r.stderr and tree(p,True)==before;rec('EPIPE output',impl(e))
   finally:os.close(wr)
  valid('hostile environment ignored by native children',NATIVE,env={'PATH':'','LD_PRELOAD':'/no/such.so','LD_LIBRARY_PATH':'/no/such'})
  # One bit at every signed envelope byte; deterministically sampled payload mutations.
  for i in range(256):
   b=bytearray(PACK);b[i]^=1<<(i%8);rejected('envelope byte '+str(i),bytes(b))
  for i in range(128):
   b=bytearray(PACK);at=rng.randrange(256,len(b));b[at]^=1<<rng.randrange(8);rejected('payload bit sample '+str(i),bytes(b))
  for n in (0,1,47,48,191,192,255,256,10372,51384,56261,len(PACK)-1):rejected('truncated '+str(n),PACK[:n])
  for b in (b'\0',b'x',b'\0'*4096,PACK):rejected('surplus '+str(len(b))+' '+str(b[:1]),PACK+b)
  for i in range(20):
   b=bytearray(PACK)
   for _ in range(4):b[rng.randrange(len(b))]^=1<<rng.randrange(8)
   rejected('multi bit '+str(i),bytes(b))
  # All tracked dir/file/partial-write checkpoints and independent verifier failure.
  for phase in ['after-root',*(f'dir-{i}' for i in range(1,9)),'after-dirs',*(f'partial-{i}' for i in range(1,34)),*(f'file-{i}' for i in range(1,34)),'before-verifier','verifier-fail']:
   e=t/'probe';e.write_bytes(layout(phase));e.chmod(0o755);refuse(invoke(p,e));assert tree(p,True)==before,phase;rec('cleanup '+phase,'KU probe')
  e=t/'probe';e.write_bytes(layout('cleanup-residue'));e.chmod(0o755);r=invoke(p,e)
  assert r.returncode==2 and not r.stdout and NAME.fullmatch(r.stderr)
  q=p/r.stderr.strip().decode();assert {x.name for x in q.iterdir()}=={'unknown-residue'};shutil.rmtree(q);assert tree(p,True)==before;rec('untracked cleanup residue reported','KU probe')
  for limit in (10,12,14,16,18,20,24,32):
   r=invoke(p,NATIVE,pre=lambda:resource.setrlimit(resource.RLIMIT_NOFILE,(limit,limit)))
   if r.returncode==0:shutil.rmtree(accept(p,r))
   else:refuse(r)
   assert tree(p,True)==before;rec('native RLIMIT_NOFILE '+str(limit),'KU production')
  def stage_now():
   q=[x for x in p.iterdir() if x.name.startswith('.pz-stage-') and x!=old];assert len(q)==1;return q[0]
  e=t/'probe';e.write_bytes(layout('stop-before-verifier'));e.chmod(0o755)
  r=stop(p,e,'stop-before-verifier',lambda a,b:False);assert (r.returncode,r.stdout,r.stderr)==(-signal.SIGKILL,b'',b'')
  q=stage_now();inspect(q);shutil.rmtree(q);assert tree(p,True)==before;rec('real SIGKILL leaves unacknowledged private residue','KU probe')
  # Parent stopped after exact sealing and child stopped after FD3 placement.
  for phase in ('stop-verifier-sealed','stop-verifier-child'):
   e.write_bytes(layout(phase))
   def observe(pp,pid):
    q=stage_now();inspect(q);matches=[]
    for fd in pathlib.Path(f'/proc/{pid}/fd').iterdir():
     if 'memfd:pz-ku-fd-verifier' in os.readlink(fd):
      with fd.open('rb') as f:assert fcntl.fcntl(f,getattr(fcntl,'F_GET_SEALS',1034))==0x3f and f.read()==KT.read_bytes()
      matches.append(fd)
    assert len(matches)==1
    if phase=='stop-verifier-child':
     s=os.stat(f'/proc/{pid}/fd/3');want=(q/'profile').stat();assert (s.st_dev,s.st_ino)==(want.st_dev,want.st_ino)
    return True
   r=stop(p,e,phase,observe);shutil.rmtree(accept(p,r));assert tree(p,True)==before;rec('exact sealed KT and '+phase,'KU probe')
  # Deliberately change profile after stage complete, independent KT refuses and cleanup.
  e.write_bytes(layout('stop-before-verifier'))
  def alter(pp,pid):
   q=stage_now()/'profile/ABI.md';b=bytearray(q.read_bytes());b[0]^=1;q.write_bytes(b);return True
  refuse(stop(p,e,'stop-before-verifier',alter));assert tree(p,True)==before;rec('post-write profile corruption independently refused','KU probe')
  # Actual chroot: only executable and stage parent, no procfs or host source.
  jail=t/'jail';jail.mkdir(mode=0o700);jp=jail/'parent';jp.mkdir(mode=0o700);shutil.copy2(NATIVE,jail/'ku')
  refuse(invoke(jp,'/ku',root=jail));assert not list(jp.iterdir());rec('minimal chroot no signature libraries refused','KU chroot')
  for source in ('/lib64/ld-linux-x86-64.so.2','/lib/x86_64-linux-gnu/libc.so.6','/lib/x86_64-linux-gnu/libsodium.so.23'):
   q=jail/source.lstrip('/');q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,q)
  for i,e in enumerate(exes):
   n='stage-'+str(i);shutil.copy2(e,jail/n)
   r=invoke(jp,'/'+n,root=jail)
   if e==LEGACY:refuse(r);assert not list(jp.iterdir());rec('frozen KH no-procfs refusal','KH chroot')
   else:
    q=accept(jp,r);verify_child(q);shutil.rmtree(q);assert not list(jp.iterdir());rec('no-procfs stage success '+str(i),'KU/C chroot')
  assert not (jail/'proc').exists();rec('no procfs in chroot','external fixture')
 with open(out,'w',newline='') as f:w=csv.writer(f);w.writerow(['case','status','implementations']);w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
