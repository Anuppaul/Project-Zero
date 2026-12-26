"""External independent acceptance tests for exact native candidate lifecycle."""
import csv,fcntl,os,pathlib,shutil,signal,stat,struct,subprocess as sp,sys,tempfile,time
from kit_catalog import *
from layout import layout
def deploy_layout(probe=None):return layout('deploy',probe)
def recovery_layout(probe=None):return layout('recovery',probe)
NATIVE=R/'dbes-host-launch-kit-recovery';INSTALL=R/'dbes-host-launch-kit-deploy'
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
 dm=modes()
 for d in DIRS[1:]:(p/d).mkdir(mode=dm[d])
 for n,(off,size,mode,d) in FILES.items():q=p/n;q.write_bytes(PLAIN[off:off+size]);q.chmod(mode)
def token(p):
 s=p.lstat();return struct.pack('<QQ',s.st_dev,s.st_ino)
def report(p,states):
 assert len(states)==3
 b=bytearray(MAGIC)
 for n,st in zip(NAMES,states):
  q=p/n
  if not st:assert not q.exists() and not q.is_symlink();b.extend(bytes(32))
  else:
   s=q.lstat();b.extend(struct.pack('<IIQQII',st,0,s.st_dev,s.st_ino,s.st_mode,s.st_uid))
 return bytes(b)
import ctypes as C
class Filter(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint32)]
class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def install(deny=(),readonly=False):
 LD,JEQ,JSET,RET=0x20,0x15,0x45,0x06;ALLOW,DENY=0x7fff0000,0x00050001
 ins=[(LD,0,0,4),(JEQ,1,0,0xc000003e),(RET,0,0,DENY),(LD,0,0,0)]
 if readonly:
  deny=(*deny,74,83,84,87,82,258,263,264,316,85,86,88,265,266,76,77,90,91,268,322,319)
  ins += [(JEQ,0,4,257),(LD,0,0,32),(JSET,0,1,0x400000|0x400|0x200|0x40|3),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 for n in deny:ins += [(JEQ,0,1,n),(RET,0,0,DENY)]
 ins.append((RET,0,0,ALLOW));arr=(Filter*len(ins))(*(Filter(*i) for i in ins));p=Prog(len(ins),arr);libc=C.CDLL(None,use_errno=True)
 if libc.prctl(38,1,0,0,0) or libc.prctl(22,2,C.byref(p),0,0):os._exit(77)
cases=[]
def case(name):cases.append((name,'PASS'))
def inv(p,states):check(invoke(p,NATIVE,['inventory']),report(p,states))
def cmd(p,c,data=b'',want=b'',exe=INSTALL):check(invoke(p,exe,[c],data),want)
ADMIT=('ADMITTED '+CHASH+'\n').encode()
STAGED=('STAGED '+STAGE+'\n').encode()
PUBLISHED=('PUBLISHED '+DEST+'\n').encode()
OBS_STAGE=('OBSERVED_STAGE '+STAGE+'\n').encode()
OBS_DEST=('OBSERVED_PUBLISHED '+DEST+'\n').encode()
def probe(p,kind,point,command,data):
 e=p.parent/(kind+'-'+point);e.write_bytes((deploy_layout if kind=='deploy' else recovery_layout)(point));e.chmod(0o755)
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
 assert fd==3
 with tempfile.TemporaryFile() as inp:
  inp.write(data);inp.seek(0)
  child=sp.Popen([e,command],stdin=inp,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(fd,),env={'PATH':''})
  try:
   deadline=time.monotonic()+15
   while time.monotonic()<deadline:
    pid,st=os.waitpid(child.pid,os.WUNTRACED|os.WNOHANG)
    if pid:
     assert os.WIFSTOPPED(st),(point,st);break
    time.sleep(.005)
   else:raise AssertionError('probe did not stop '+point)
   cmd(p,'inspect');cmd(p,'inventory',exe=NATIVE)
   child.kill();assert child.wait(timeout=5)==-signal.SIGKILL
  finally:
   if child.poll() is None:child.kill();child.wait()
   child.stdout.close();child.stderr.close();os.close(fd)
def main():
 from verify_package import validate,verify_installed,OVERLAY_ARCHIVE
 filedata,ds,_,_=validate(COMP,CHASH,MHASH)
 with tempfile.TemporaryDirectory(dir=R.parent,prefix='.r28p-test-') as td:
  base=pathlib.Path(td);p=base/'parent';p.mkdir(mode=0o700);s=p/STAGE;d=p/DEST;r=p/RETAINED
  cmd(p,'inspect',want=b'EMPTY\n');inv(p,[0,0,0]);case('empty')
  cmd(p,'admit',COMP,ADMIT);assert not list(p.iterdir());case('read-only-admission')
  for name,b in [('empty',b''),('short',COMP[:-1]),('extra',COMP+b'x'),('old-rc2',(ROOT/'r28e/dist/project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64.tar.gz').read_bytes())]+[(f'flip-{i}',COMP[:i]+bytes([COMP[i]^1])+COMP[i+1:]) for i in (0,1,len(COMP)//2,len(COMP)-1)]:
   for c in ('admit','stage'):
    cmd(p,c,b);assert not list(p.iterdir());case(c+'-bad-'+name)
  for c in ('publish','sync-published','unknown','retain','restore'):
   cmd(p,c,exe=NATIVE if c in ('retain','restore') else INSTALL);case('empty-refuse-'+c)
  p.chmod(0o755);cmd(p,'stage',COMP);cmd(p,'inventory',exe=NATIVE);p.chmod(0o700);case('parent-mode')
  fd=os.open(p,os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  try:cmd(p,'stage',COMP);cmd(p,'inventory',exe=NATIVE);assert not list(p.iterdir())
  finally:os.close(fd)
  case('lock-contention')
  cmd(p,'stage',COMP,STAGED);verify_installed(filedata,ds,s);case('stage-exact-external')
  cmd(p,'inspect',want=OBS_STAGE);inv(p,[1,0,0]);case('stage-native-exact')
  vf=ROOT/'r28f/dbes-verify-tree';check(invoke(s,vf,[]),b'');case('old-payload-tree-verifier-refuses-launch-kit-plane')
  fd=os.open(s,os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
  try:
   cmd(p,'inspect',want=OBS_STAGE);inv(p,[1,0,0]);cmd(p,'publish');cmd(p,'retain',token(s),exe=NATIVE)
  finally:os.close(fd)
  case('shared-root-lock-blocks-publication-and-transfer')
  fd=os.open(s,os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  try:cmd(p,'inspect');inv(p,[2,0,0]);cmd(p,'publish');cmd(p,'retain',token(s),exe=NATIVE)
  finally:os.close(fd)
  case('exclusive-root-lock-blocks-all-verification-and-transfer')
  cmd(p,'stage',COMP);cmd(p,'admit',COMP,ADMIT);case('stage-no-overwrite-admit-still-valid')
  for n,(off,size,mode,digest) in FILES.items():
   q=s/n;b=q.read_bytes()
   if b:q.write_bytes(bytes([b[0]^1])+b[1:])
   else:q.write_bytes(b'x')
   cmd(p,'inspect');cmd(p,'publish');inv(p,[2,0,0]);assert not d.exists()
   q.write_bytes(b);case('file-mutation-'+n)
  for n in DIRS[1:]:
   q=s/n;original=ds[n];q.chmod(0o755 if original==0o700 else 0o700);cmd(p,'inspect');cmd(p,'publish');inv(p,[2,0,0]);q.chmod(original);case('dir-mode-'+n)
  q=s/next(iter(FILES));b=q.read_bytes();mode=stat.S_IMODE(q.stat().st_mode)
  q.chmod(0o600);cmd(p,'publish');inv(p,[2,0,0]);q.chmod(mode);case('file-mode')
  q.unlink();cmd(p,'publish');inv(p,[2,0,0]);q.write_bytes(b);q.chmod(mode);case('missing-file')
  for typ in ('symlink','hardlink','fifo','directory'):
   q.unlink();outside=base/'outside';outside.write_bytes(b);outside.chmod(mode)
   if typ=='symlink':q.symlink_to(outside)
   elif typ=='hardlink':os.link(outside,q)
   elif typ=='fifo':os.mkfifo(q,mode)
   else:q.mkdir()
   cmd(p,'publish');inv(p,[2,0,0]);assert outside.read_bytes()==b
   if typ=='directory':q.rmdir()
   else:q.unlink()
   q.write_bytes(b);q.chmod(mode);outside.unlink();case('bad-member-'+typ)
  (s/'extra').write_text('foreign');cmd(p,'publish');inv(p,[2,0,0]);(s/'extra').unlink();case('extra-member')
  tk=token(s);cmd(p,'retain',b'0'*16,exe=NATIVE);cmd(p,'retain',tk+b'x',exe=NATIVE);assert s.exists();case('invalid-guard')
  cmd(p,'retain',tk,b'RETAINED\n',NATIVE);assert token(r)==tk;inv(p,[0,0,1]);case('retain-exact')
  cmd(p,'restore',tk,b'RESTORED\n',NATIVE);assert token(s)==tk;inv(p,[1,0,0]);case('restore-exact')
  d.mkdir(mode=0o700);cmd(p,'publish');cmd(p,'inspect');cmd(p,'retain',tk,exe=NATIVE);d.rmdir();case('final-collision')
  cmd(p,'publish',want=PUBLISHED);assert token(d)==tk and not s.exists();verify_installed(filedata,ds,d);cmd(p,'inspect',want=OBS_DEST);inv(p,[0,1,0]);case('publish-exact')
  cmd(p,'publish');cmd(p,'stage',COMP);cmd(p,'retain',tk,exe=NATIVE);case('published-no-overwrite')
  before=snap(p);cmd(p,'sync-published',want=('SYNCED '+DEST+'\n').encode());assert snap(p)==before;case('published-explicit-resync')
  check(invoke(p,INSTALL,['sync-published'],pre=lambda:install((74,))),b'');assert snap(p)==before;case('published-resync-fsync-denied')
  q=d/next(iter(FILES));b=q.read_bytes();q.write_bytes(b+b'x');cmd(p,'sync-published');q.write_bytes(b);case('published-resync-mutated-refusal')
  # The old payload deployers must reject the detached host launch kit archive.
  for source in ('r28e/dbes-deploy-rc2','r28g/dbes-deploy','r28k/dbes-control-deploy','r28n/dbes-host-overlay-deploy'):
   old=ROOT/source;before=snap(p);check(invoke(p,old,['stage'],COMP),b'');assert snap(p)==before;case('old-payload-deployer-refuses-launch-kit-'+old.name)
  # Reject old control archive on the new bootstrap without changing old control slots.
  oldraw=(ROOT/'r28k/dist/project-zero-dbes-control-1.1.0-lab.1-linux-x86_64.tar.gz').read_bytes()
  before=snap(p);cmd(p,'admit',oldraw);assert snap(p)==before;case('new-launch-kit-refuses-old-control-archive')
  oldoverlay=(ROOT/'r28n/dist'/OVERLAY_ARCHIVE).read_bytes();before=snap(p);cmd(p,'admit',oldoverlay);assert snap(p)==before;case('new-launch-kit-refuses-old-overlay-archive')
  verify_installed(filedata,ds,d);case('published-launch-kit-tree-exact')
  shutil.rmtree(d)
  for point in ('input-admitted','input-sealed','decoder-complete','expanded-admitted','stage-created','file-1','file-'+str(len(FILES)//2),'file-'+str(len(FILES)),'files-complete','verified','stage-synced','before-rename','after-rename','after-parent-sync'):
   publishing=point in ('before-rename','after-rename','after-parent-sync')
   if publishing:cmd(p,'stage',COMP,STAGED)
   probe(p,'deploy',point,'publish' if publishing else 'stage',b'' if publishing else COMP)
   if point in ('input-admitted','input-sealed','decoder-complete','expanded-admitted'):inv(p,[0,0,0])
   elif point in ('after-rename','after-parent-sync'):inv(p,[0,1,0]);cmd(p,'inspect',want=OBS_DEST);cmd(p,'sync-published',want=('SYNCED '+DEST+'\n').encode());shutil.rmtree(d)
   else:
    status=2 if point in ('stage-created','file-1','file-'+str(len(FILES)//2)) else 1
    inv(p,[status,0,0]);tk=token(s);cmd(p,'retain',tk,b'RETAINED\n',NATIVE);inv(p,[0,0,status])
    if status==1:cmd(p,'restore',tk,b'RESTORED\n',NATIVE);cmd(p,'publish',want=PUBLISHED);shutil.rmtree(d)
    else:cmd(p,'restore',tk,exe=NATIVE);assert token(r)==tk;shutil.rmtree(r)
   case('SIGKILL-'+point)
  for point in ('before-rename','after-rename','after-sync'):
   cmd(p,'stage',COMP,STAGED);tk=token(s);probe(p,'recovery',point,'retain',tk)
   if point=='before-rename':inv(p,[1,0,0]);cmd(p,'retain',tk,b'RETAINED\n',NATIVE)
   else:inv(p,[0,0,1])
   cmd(p,'restore',tk,b'RESTORED\n',NATIVE);shutil.rmtree(s);case('recovery-SIGKILL-'+point)
  for point in ('before-rename','after-rename','after-sync'):
   cmd(p,'stage',COMP,STAGED);tk=token(s);cmd(p,'retain',tk,b'RETAINED\n',NATIVE);probe(p,'recovery',point,'restore',tk)
   if point=='before-rename':inv(p,[0,0,1]);cmd(p,'restore',tk,b'RESTORED\n',NATIVE)
   else:inv(p,[1,0,0])
   cmd(p,'publish',want=PUBLISHED);shutil.rmtree(d);case('restore-SIGKILL-'+point)
  for point,cmdname,result in [('fail-file-sync','stage',[2,0,0]),('fail-stage-sync','stage',[1,0,0]),('fail-publish-sync','publish',[0,1,0])]:
   e=base/point;e.write_bytes(deploy_layout(point));e.chmod(0o755)
   if cmdname=='publish':cmd(p,'stage',COMP,STAGED)
   cmd(p,cmdname,COMP if cmdname=='stage' else b'',exe=e);inv(p,result)
   if result[1]:cmd(p,'sync-published',want=('SYNCED '+DEST+'\n').encode())
   shutil.rmtree(s if result[0] else d);case(point)
  cmd(p,'stage',COMP,STAGED);tk=token(s);before=snap(p)
  check(invoke(p,NATIVE,['inventory'],pre=lambda:install(readonly=True)),report(p,[1,0,0]));assert snap(p)==before;case('inventory-read-only-syscall-filter')
  check(invoke(p,INSTALL,['publish'],pre=lambda:install((316,))),b'');assert snap(p)==before;case('publish-rename-denied')
  check(invoke(p,NATIVE,['retain'],tk,pre=lambda:install((316,))),b'');assert snap(p)==before;case('retain-rename-denied')
  check(invoke(p,NATIVE,['inventory'],pre=lambda:install((17,))),report(p,[2,0,0]));assert snap(p)==before;case('inventory-read-denied')
  check(invoke(p,NATIVE,['retain'],tk,pre=lambda:install((74,))),b'');assert token(r)==tk and not s.exists();case('retain-parent-sync-denied')
  check(invoke(p,NATIVE,['restore'],tk,pre=lambda:install((17,))),b'');assert token(r)==tk and not s.exists();case('restore-read-denied')
  cmd(p,'restore',tk,b'RESTORED\n',NATIVE);shutil.rmtree(s)
  # Unsafe roots: refusal without following or mutating.
  s.symlink_to(base);cmd(p,'inspect');inv(p,[3,0,0]);cmd(p,'retain',token(s),exe=NATIVE);assert s.is_symlink();s.unlink();case('unsafe-root')
  assert not list(p.iterdir())
  # Old release directory names remain outside new lifecycle authority.
  legacy=p/'project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64';legacy.mkdir();(legacy/'foreign').write_text('preserve');before=snap(p)
  cmd(p,'inspect',want=b'EMPTY\n');inv(p,[0,0,0]);cmd(p,'stage',COMP,STAGED);cmd(p,'publish',want=PUBLISHED);shutil.rmtree(d);assert snap(p)==before;case('legacy-domain-preservation')
 with (pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'cases.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['case','result']);w.writerows(cases)
 print(f'{len(cases)} detached native bootstrap case groups passed')
if __name__=='__main__':main()
