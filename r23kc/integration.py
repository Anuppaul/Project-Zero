"""External differential, fault and concurrency tests for native rollback."""
import csv,fcntl,os,pathlib,random,runpy,signal,stat,subprocess as sp,sys,tempfile,time
R=pathlib.Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23jc-abs/test.py'));A,stage=T['A'],T['stage']
G=[sys.executable,R.parent/'r23g/activate.py'];KC=[R/'rollback-native'];KA=[R.parent/'r23ka/activate-native'];KB=[R.parent/'r23kb/status-recover']
MAX=2**63-1
def state(g,c,p=None):return A.encode(dict(generation=g,current=c,previous=p))
def run(head,root,op,*args):return sp.run([*head,root,op,*map(str,args)],capture_output=True,timeout=15)
def main(out):
 rows=[]
 def ok(label,cond,detail=''):
  assert cond,(label,detail)
  rows.append((label,detail if isinstance(detail,(int,float)) else 'pass'))
 def ack(p,want):ok('exact acknowledgement',(p.returncode,p.stdout,p.stderr)==(0,want,b''),(p.returncode,p.stdout,p.stderr))
 with tempfile.TemporaryDirectory() as d:
  t=pathlib.Path(d);root=t/'root';root.mkdir(mode=0o700)
  a,b,c=[stage(root).name for _ in range(3)]
  ptr=root/A.STATE;pending=root/A.PENDING;good=state(2,b,a);want=state(3,a)
  def put(raw):
   ptr.unlink(missing_ok=True)
   if raw is not None:ptr.write_bytes(raw);ptr.chmod(0o600)
  def raw():return ptr.read_bytes() if ptr.exists() else None
  def scratch(data=b'partial',mode=0o600):pending.write_bytes(data);pending.chmod(mode)
  def snap(p):
   try:
    s=p.lstat()
   except FileNotFoundError:return None
   v=os.readlink(p) if stat.S_ISLNK(s.st_mode) else p.read_bytes() if stat.S_ISREG(s.st_mode) and s.st_mode&0o400 else None
   return (s.st_ino,s.st_mode,s.st_nlink,s.st_size,v)
  def denied(head,g):
   before=snap(ptr);residue=snap(pending);p=run(head,root,'rollback',g)
   ok('refusal no stdout',p.returncode==1 and not p.stdout,(p.returncode,p.stdout,p.stderr))
   ok('refusal preserves pointer',snap(ptr)==before)
   ok('refusal preserves pending',snap(pending)==residue)
  def successful(head,g,expected):
   before=ptr.stat().st_ino
   ack(run(head,root,'rollback',g),expected)
   ok('canonical pointer atomic replacement',raw()==expected and ptr.stat().st_ino!=before and stat.S_IMODE(ptr.stat().st_mode)==0o600 and ptr.stat().st_nlink==1)
   ok('pending absent',not pending.exists())
  for generation in (2,9,10,99,100,999,10**18,MAX-1):
   for head in (G,KC):
    put(state(generation,b,a));scratch()
    successful(head,generation,state(generation+1,a));denied(head,generation);denied(head,generation+1)
  for prior,gen in ((None,0),(state(1,a),1),(state(2,b),2),(good,0),(good,1),(good,3),(state(MAX,b,a),MAX)):
   for head in (G,KC):
    put(prior);scratch();denied(head,gen);pending.unlink()
  for g in ('','+2','02',' 2','2 ','2x','-2','9223372036854775808','999999999999999999999999'):
   put(good);scratch();denied(KC,g);pending.unlink()
  for argv in ([],[root],[root,'rollback'],[root,'rollbackx','2'],[root,'rollback','2','extra'],[root,'status','2']):
   put(good);p=sp.run([*KC,*argv],capture_output=True,timeout=15)
   ok('strict CLI',p.returncode==1 and not p.stdout and raw()==good)
  # Signed canonical input mutations: every invalid record refuses unchanged.
  variants=[b'',b'{}',good+b'\n',good.replace(b':2',b':02'),good.replace(b':2',b':2.0'),good.replace(b':2',b':true'),good.replace(b':2',b':9223372036854775808'),state(1,b,a),state(0,b,a),state(2,b,b),b'x'*513]
  variants.extend(good[:i] for i in range(len(good)))
  rng=random.Random(2303)
  for _ in range(96):
   x=bytearray(good);i=rng.randrange(len(x));x[i]^=1<<rng.randrange(8);variants.append(bytes(x))
  for v in variants:
   try:q=A.decode(v);expected=state(3,a) if q['generation']==2 and q['previous']==a else None
   except (ValueError,UnicodeError,A.S.Refusal):expected=None
   for head in (G,KC):
    put(v);scratch()
    if expected is None:denied(head,2)
    else:successful(head,2,expected)
    pending.unlink(missing_ok=True)
  # All previous-stage profile and tool files are independently verified; corruption in
  # current is explicitly recoverable, not a requirement of rollback.
  for name in (a,b):
   for f in sorted((root/name).rglob('*')):
    if not f.is_file():continue
    old=f.read_bytes();f.write_bytes(bytes([old[0]^1])+old[1:] if old else b'x')
    try:
     for head in (G,KC):
      put(good);scratch()
      if name==a:denied(head,2)
      else:successful(head,2,want)
      pending.unlink(missing_ok=True)
    finally:f.write_bytes(old)
   for rel in ('','tools','profile'):
    f=root/name/rel/'extra';f.write_bytes(b'x')
    for head in (G,KC):
     put(good);scratch()
     if name==a:denied(head,2)
     else:successful(head,2,want)
     pending.unlink(missing_ok=True)
    f.unlink()
   for rel in ('','tools','profile','tools/verify-profile','tools/launch-static'):
    f=root/name/rel;mode=stat.S_IMODE(f.stat().st_mode);f.chmod(0o777)
    for head in (G,KC):
     put(good);scratch()
     if name==a:denied(head,2)
     else:successful(head,2,want)
     pending.unlink(missing_ok=True)
    f.chmod(mode)
   saved=root/'saved';(root/name).rename(saved)
   for kind in ('missing','symlink'):
    if kind=='symlink':(root/name).symlink_to(saved,target_is_directory=True)
    for head in (G,KC):
     put(good);scratch()
     if name==a:denied(head,2)
     else:successful(head,2,want)
     pending.unlink(missing_ok=True)
    if kind=='symlink':(root/name).unlink()
   saved.rename(root/name)
  for mode in (0,0o200,0o400,0o600,0o644,0o700):
   for head in (G,KC):
    put(good);scratch(mode=mode)
    if mode&~0o600:denied(head,2)
    else:successful(head,2,want)
    pending.unlink(missing_ok=True)
  sent=t/'sentinel';sent.write_bytes(b'sentinel');sent.chmod(0o600)
  for kind in ('symlink','hardlink','fifo','directory','oversize'):
   for head in (G,KC):
    put(good)
    if kind=='symlink':pending.symlink_to(sent)
    elif kind=='hardlink':os.link(sent,pending)
    elif kind=='fifo':os.mkfifo(pending,0o600)
    elif kind=='directory':pending.mkdir(mode=0o700)
    else:scratch(b'x'*513)
    denied(head,2);ok('sentinel preserved',sent.read_bytes()==b'sentinel')
    pending.rmdir() if kind=='directory' else pending.unlink()
  for mode in (0,0o400,0o644,0o700):
   put(good);fd=os.open(ptr,os.O_RDONLY);ptr.chmod(mode);scratch()
   try:
    for head in (G,KC):
     denied(head,2);ok('mode-refused bytes through pre-open fd',os.pread(fd,512,0)==good)
   finally:os.close(fd);pending.unlink()
  for kind in ('symlink','hardlink','fifo','directory'):
   ptr.unlink()
   if kind=='symlink':ptr.symlink_to(sent)
   elif kind=='hardlink':os.link(sent,ptr)
   elif kind=='fifo':os.mkfifo(ptr,0o600)
   else:ptr.mkdir(mode=0o700)
   scratch()
   for head in (G,KC):denied(head,2)
   pending.unlink();ptr.rmdir() if kind=='directory' else ptr.unlink();put(good)
  alias=t/'alias';alias.symlink_to(root,target_is_directory=True)
  p=run(KC,alias,'rollback',2);ok('parent symlink rejected',p.returncode==1 and raw()==good)
  root.chmod(0o755);p=run(KC,root,'rollback',2);ok('parent mode refused',p.returncode==1 and raw()==good);root.chmod(0o700)
  # Native SIGKILL, before or after publication, with healthy or missing current.
  for missing in (False,True):
   if missing:(root/b).rename(root/'missing-current')
   for phase in ('created','written','file-synced','renamed','directory-synced'):
    put(good)
    p=sp.Popen([R/('probe-'+phase),root,'rollback','2'],stdout=sp.PIPE,stderr=sp.PIPE,umask=0o777)
    _,s=os.waitpid(p.pid,os.WUNTRACED);ok('native publication checkpoint',os.WIFSTOPPED(s) and os.WSTOPSIG(s)==signal.SIGSTOP)
    p.kill();o,e=p.communicate(timeout=5);ok('actual SIGKILL',p.returncode==-9 and not o and not e)
    post=phase in ('renamed','directory-synced');ok('crash exact old/new pointer',raw()==(want if post else good))
    ok('crash scratch boundary',pending.exists()!=post)
    if not post and missing:
     p=run(KB,root,'recover');ok('KB refuses invalid active without cleaning scratch',p.returncode==1 and pending.exists())
     successful(KC,2,want)
    else:
     ack(run(KB,root,'recover'),want if post else good);ok('KB recover cleans scratch',not pending.exists())
     if not post:successful(KC,2,want)
     else:denied(KC,2)
    ack(run(KB,root,'status'),want)
   if missing:(root/'missing-current').rename(root/b)
  # Contending CAS: rollback vs rollback and rollback vs activate share the same lock.
  for mode in ('rollback','activate'):
   for _ in range(12):
    put(good)
    other=[*KC,root,'rollback','2'] if mode=='rollback' else [*KA,root,'activate','2',c]
    ps=[sp.Popen(argv,stdout=sp.PIPE,stderr=sp.PIPE) for argv in ([*KC,root,'rollback','2'],other)]
    replies=[p.communicate(timeout=15) for p in ps]
    ok('exactly one CAS winner',sorted(p.returncode for p in ps)==[0,1] and raw() in (want,state(3,c,b)) and not pending.exists())
    ok('winner ack matches commit',sum(o==raw() for o,e in replies)==1)
  # KB readers and recoverer wait behind KC holding exclusive lock after rename.
  for _ in range(6):
   put(good)
   p=sp.Popen([R/'probe-renamed',root,'rollback','2'],stdout=sp.PIPE,stderr=sp.PIPE)
   _,s=os.waitpid(p.pid,os.WUNTRACED);ok('rollback stopped post-rename',os.WIFSTOPPED(s))
   qs=[sp.Popen([*KB,root,op],stdout=sp.PIPE,stderr=sp.PIPE) for op in ('status','recover')]
   time.sleep(.08);ok('reader waits for rollback publication',all(q.poll() is None for q in qs))
   p.send_signal(signal.SIGCONT);o,e=p.communicate(timeout=5);ok('rollback ack',p.returncode==0 and o==want and not e)
   for q in qs:
    o,e=q.communicate(timeout=5);ok('reader full state',q.returncode==0 and o==want and not e)
  # Native bounded admission timeout and failed acknowledgement after durable syscall ordering.
  put(good);fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_SH)
  try:
   start=time.monotonic();p=run(KC,root,'rollback',2);elapsed=time.monotonic()-start
   ok('full 10s lock timeout',p.returncode==1 and not p.stdout and b'lock.timeout' in p.stderr and raw()==good and 9.8<=elapsed<14,elapsed)
  finally:os.close(fd)
  with open('/dev/full','wb') as f:p=sp.run([*KC,root,'rollback','2'],stdout=f,stderr=sp.PIPE,timeout=15)
  ok('failed stdout but committed rollback',p.returncode==1 and raw()==want and not pending.exists());denied(KC,2)
  ack(run(KB,root,'status'),want)
 with open(out,'w',newline='') as f:
  w=csv.writer(f);w.writerow(['assertion','detail']);w.writerows(rows)
 print(len(rows),'assertions passed')
if __name__=='__main__':main(sys.argv[1])
