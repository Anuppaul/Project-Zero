"""External integration evidence using frozen G, KA and J-C fixtures."""
import csv,fcntl,os,pathlib,random,runpy,signal,stat,subprocess as sp,sys,tempfile,time
R=pathlib.Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23jc-abs/test.py'))
A,stage=T['A'],T['stage']
BASE=[sys.executable,R.parent/'r23g/activate.py']
NATIVE=[R/'status-recover']
def state(g,c,p=None):return A.encode(dict(generation=g,current=c,previous=p))
EMPTY=A.encode(A.EMPTY)
def invoke(head,root,op):return sp.run([*head,root,op],capture_output=True,timeout=15)
def main(out):
 rows=[]
 def ok(label,cond,detail=''):
  assert cond,(label,detail)
  rows.append((label,detail if isinstance(detail,(int,float)) else 'pass'))
 with tempfile.TemporaryDirectory() as d:
  t=pathlib.Path(d);root=t/'root';root.mkdir(mode=0o700)
  a,b,c=[stage(root).name for _ in range(3)]
  ptr=root/A.STATE;pending=root/A.PENDING
  def put(raw):
   ptr.unlink(missing_ok=True)
   if raw is not None:ptr.write_bytes(raw);ptr.chmod(0o600)
  def raw():return ptr.read_bytes() if ptr.exists() else None
  def scratch(data=b'partial',mode=0o600):pending.write_bytes(data);pending.chmod(mode)
  def check(op,want,head=NATIVE):
   before=raw();before_id=ptr.stat().st_ino if ptr.exists() else None
   p=invoke(head,root,op)
   ok('ack '+op,(p.returncode,p.stdout)==(0,want) if want is not None else (p.returncode,p.stdout)==(1,b''),(p.returncode,p.stdout,p.stderr))
   ok('committed pointer unchanged',raw()==before and (ptr.stat().st_ino if ptr.exists() else None)==before_id)
   if want is not None:ok('success stderr empty',not p.stderr)
  for record in (None,state(1,a),state(2,b,a),state(2**63-1,a,c)):
   for head in (BASE,NATIVE):
    put(record);scratch()
    check('status',record or EMPTY,head);ok('status ignores safe pending',pending.read_bytes()==b'partial')
    check('recover',record or EMPTY,head);ok('recover removes safe pending',not pending.exists())
    check('recover',record or EMPTY,head)
  # Mutated state: invalid input cannot cause pending cleanup; parser full acceptance tested separately.
  good=state(2,b,a)
  corrupted=[b'',b'{}',good+b'\n',good.replace(b':2',b':02'),good.replace(b':2',b':true'),good.replace(b':2',b':9223372036854775808'),state(1,b,a),state(2,b,b),state(0,b),b'x'*513]
  corrupted.extend(good[:i] for i in range(len(good)))
  rng=random.Random(23023)
  for _ in range(96):
   x=bytearray(good);i=rng.randrange(len(x));x[i]^=1<<rng.randrange(8);corrupted.append(bytes(x))
  for v in corrupted:
   try: decoded=A.decode(v);want=v if decoded['current'] in (a,b,c) else None
   except (ValueError,UnicodeError,A.S.Refusal):want=None
   for op in ('status','recover'):
    put(v);scratch();check(op,want)
    ok('pending mutation policy',pending.exists()==(op=='status' or want is None))
    pending.unlink(missing_ok=True)
  put(good)
  # Every frozen profile file and both tools: bit mutation with unchanged length.
  files=[p for p in (root/b).rglob('*') if p.is_file()]
  for file in files:
   old=file.read_bytes();bad=bytes([old[0]^1])+old[1:] if old else b'x'
   file.write_bytes(bad);scratch()
   for op in ('status','recover'):check(op,None);ok('corrupt stage preserves pending',pending.exists())
   file.write_bytes(old);pending.unlink()
  for rel in ('','tools','profile'):
   p=root/b/rel/'unexpected';p.write_bytes(b'x');scratch()
   check('status',None);check('recover',None);ok('extra stage entry preserves pending',pending.exists())
   pending.unlink();p.unlink()
  for rel in ('','tools','profile','tools/verify-profile','tools/launch-static'):
   p=root/b/rel;mode=stat.S_IMODE(p.stat().st_mode);p.chmod(0o777);scratch()
   check('status',None);check('recover',None);ok('invalid stage mode preserves pending',pending.exists())
   p.chmod(mode);pending.unlink()
  (root/b).rename(root/'saved-b');scratch();check('status',None);check('recover',None);ok('missing stage preserves pending',pending.exists());(root/b).symlink_to(root/'saved-b',target_is_directory=True);check('status',None);check('recover',None);ok('symlink stage preserves pending',pending.exists());(root/b).unlink();(root/'saved-b').rename(root/b);pending.unlink()
  # Previous stage is not verified until rollback.
  (root/a).rename(root/'saved-a');check('status',good);check('recover',good);(root/'saved-a').rename(root/a)
  for mode in (0,0o200,0o400,0o600,0o644,0o700):
   for head in (BASE,NATIVE):
    scratch(mode=mode);check('status',good,head)
    safe=not mode&~0o600;check('recover',good if safe else None,head)
    ok('pending mode policy',pending.exists()!=safe);pending.unlink(missing_ok=True)
  sent=t/'sentinel';sent.write_bytes(b'sentinel');sent.chmod(0o600)
  for kind in ('symlink','hardlink','fifo','directory','oversize'):
   for head in (BASE,NATIVE):
    if kind=='symlink':pending.symlink_to(sent)
    elif kind=='hardlink':os.link(sent,pending)
    elif kind=='fifo':os.mkfifo(pending,0o600)
    elif kind=='directory':pending.mkdir(mode=0o700)
    else:scratch(b'x'*513)
    inode=pending.lstat().st_ino
    check('status',good,head);check('recover',None,head)
    ok('unsafe scratch unchanged',pending.lstat().st_ino==inode and sent.read_bytes()==b'sentinel')
    pending.rmdir() if kind=='directory' else pending.unlink()
  for mode in (0,0o400,0o644,0o700):
   put(good);fd=os.open(ptr,os.O_RDONLY);ptr.chmod(mode)
   try:
    inode=ptr.stat().st_ino
    for op in ('status','recover'):
     p=invoke(NATIVE,root,op);ok('unsafe pointer mode',p.returncode==1 and not p.stdout and stat.S_IMODE(ptr.stat().st_mode)==mode and ptr.stat().st_ino==inode and os.pread(fd,512,0)==good)
   finally:os.close(fd)
  for kind in ('symlink','hardlink','fifo','directory'):
   ptr.unlink()
   if kind=='symlink':ptr.symlink_to(sent)
   elif kind=='hardlink':os.link(sent,ptr)
   elif kind=='fifo':os.mkfifo(ptr,0o600)
   else:ptr.mkdir(mode=0o700)
   inode=ptr.lstat().st_ino;scratch()
   for op in ('status','recover'):
    p=invoke(NATIVE,root,op);ok('unsafe committed metadata',p.returncode==1 and not p.stdout and ptr.lstat().st_ino==inode and pending.exists())
   pending.unlink();ptr.rmdir() if kind=='directory' else ptr.unlink()
   put(good)
  alias=t/'alias';alias.symlink_to(root,target_is_directory=True)
  for op in ('status','recover'):
   p=invoke(NATIVE,alias,op);ok('symlink parent refused',p.returncode==1 and not p.stdout)
   root.chmod(0o755);p=invoke(NATIVE,root,op);ok('parent mode refused',p.returncode==1 and not p.stdout);root.chmod(0o700)
  # Real K-A activation deaths across the five publication checkpoints.
  for prior,g,cand,new in ((None,0,a,state(1,a)),(state(1,a),1,b,good)):
   for phase in ('created','written','file-synced','renamed','directory-synced'):
    put(prior)
    p=sp.Popen([R.parent/'r23ka'/('probe-'+phase),root,'activate',str(g),cand],stdout=sp.PIPE,stderr=sp.PIPE,umask=0o777)
    _,s=os.waitpid(p.pid,os.WUNTRACED);ok('KA native stopped',os.WIFSTOPPED(s));p.kill();p.communicate(timeout=5);ok('KA real SIGKILL',p.returncode==-9)
    chosen=new if phase in ('renamed','directory-synced') else prior
    check('status',chosen or EMPTY);ok('status leaves KA scratch',pending.exists()==(phase in ('created','written','file-synced')))
    check('recover',chosen or EMPTY);ok('recovery after writer death',raw()==chosen and not pending.exists())
  # Recovery itself interrupted: never modifies pointer, retry idempotently syncs parent.
  for prior in (None,good):
   for phase in ('before-unlink','after-unlink','after-sync'):
    put(prior);scratch()
    p=sp.Popen([R/('probe-'+phase),root,'recover'],stdout=sp.PIPE,stderr=sp.PIPE)
    _,s=os.waitpid(p.pid,os.WUNTRACED);ok('recover native stopped',os.WIFSTOPPED(s));p.kill();p.communicate(timeout=5)
    ok('recovery SIGKILL exact state',p.returncode==-9 and raw()==prior and pending.exists()==(phase=='before-unlink'))
    check('recover',prior or EMPTY);ok('recovery retry',not pending.exists())
  # Shared readers coexist; exclusive recovery waits. Writer at publication excludes both.
  put(good);scratch();fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_SH)
  try:
   check('status',good)
   q=sp.Popen([*NATIVE,root,'recover'],stdout=sp.PIPE,stderr=sp.PIPE)
   time.sleep(.15);ok('recover waits for shared lock',q.poll() is None and pending.exists())
  finally:os.close(fd)
  o,e=q.communicate(timeout=5);ok('recover after shared lock',q.returncode==0 and o==good and not e and not pending.exists())
  for i in range(6):
   put(state(1,a))
   p=sp.Popen([R.parent/'r23ka/probe-renamed',root,'activate','1',b],stdout=sp.PIPE,stderr=sp.PIPE)
   _,s=os.waitpid(p.pid,os.WUNTRACED);ok('exclusive writer stopped',os.WIFSTOPPED(s))
   qs=[sp.Popen([*NATIVE,root,op],stdout=sp.PIPE,stderr=sp.PIPE) for op in ('status','recover')]
   time.sleep(.08);ok('both readers wait on writer',all(q.poll() is None for q in qs))
   p.send_signal(signal.SIGCONT);o,e=p.communicate(timeout=5);ok('KA acknowledgement',p.returncode==0 and o==good and not e)
   for q in qs:
    o,e=q.communicate(timeout=5);ok('reader observes full committed state',q.returncode==0 and o==good and not e)
  # Independent consumer still accepts the pointer; external rollback remains authoritative.
  data=t/'data';data.mkdir(mode=0o700)
  p=sp.run([R.parent/'r23jc-abs/launch-active',root,'2',b,'store-check',data],capture_output=True,timeout=15)
  ok('unchanged native J-C reader',p.returncode==4 and not p.stdout and not p.stderr)
  ok('G rollback',A.operate(root,'rollback',2)==dict(generation=3,current=a,previous=None))
  check('status',state(3,a));check('recover',state(3,a))
  scratch();before=raw()
  with open('/dev/full','wb') as f:p=sp.run([*NATIVE,root,'recover'],stdout=f,stderr=sp.PIPE,timeout=15)
  ok('failed ack after cleanup',p.returncode==1 and raw()==before and not pending.exists())
  # A real full-duration bounded lock timeout.
  fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX)
  try:
   start=time.monotonic();p=invoke(NATIVE,root,'status');elapsed=time.monotonic()-start
   ok('status timeout',p.returncode==1 and not p.stdout and b'lock.timeout' in p.stderr and 9.8<=elapsed<14,elapsed)
  finally:os.close(fd)
 with open(out,'w',newline='') as f:
  w=csv.writer(f);w.writerow(['assertion','detail']);w.writerows(rows)
 print(len(rows),'assertions passed')
if __name__=='__main__':main(sys.argv[1])
