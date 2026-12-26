"""External tests of native dispatch, never native candidate generation."""
import csv,ctypes as C,fcntl,os,pathlib,shutil,signal,stat,struct,subprocess as sp,sys,tempfile,time
from delivery import *
from layout import layout,SELECTORS
EXE=R/'dbes-release-run';ROWS=[]
def check(n,v=True):assert v,n;ROWS.append((n,'PASS'))
def report(out,rows=ROWS):
 with out.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(('case','result'));w.writerows(rows)
 print(len(rows),'case groups PASS')
def snap(p):
 return {str(q.relative_to(p)):(q.lstat().st_mode,q.lstat().st_ino,q.lstat().st_mtime_ns,q.read_bytes() if q.is_file() and not q.is_symlink() else None) for q in p.rglob('*')}
def call(p,r,args,data=b'',exe=EXE,pre=None,isol=None,dirflags=True):
 a=os.open(p,os.O_RDONLY|(os.O_DIRECTORY if dirflags else 0));b=os.open(r,os.O_RDONLY|(os.O_DIRECTORY if dirflags else 0))
 try:
  assert (a,b)==(3,4),(a,b)
  return sp.run([*(isol or []),str(exe),*args],input=data,capture_output=True,pass_fds=(a,b),preexec_fn=pre,timeout=55,env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin'} if isol else {'PATH':''})
 finally:os.close(b);os.close(a)
def cmd(p,r,arg,want=None,data=b'',**kw):
 args=[arg] if isinstance(arg,str) else arg
 z=call(p,r,args,data,**kw)
 assert (z.returncode,z.stdout,z.stderr)==(0,want,b'') if want is not None else (z.returncode,z.stdout,z.stderr)==(1,b'',b''),(arg,z,want)
 return z.stdout
def profile(plane):
 prefix,archive,h,m,b=PLANES[plane]
 mod={'control':K,'overlay':N,'launch':P}[plane]
 stage='.pz-'+prefix+'-stage-1.1.0-lab.1';retain='.pz-'+prefix+'-retained-1.1.0-lab.1'
 magic={'control':b'PZCPIR01','overlay':b'PZHOIR01','launch':b'PZHLIR01'}[plane]
 return mod,stage,retain,magic
def inventory(p,plane,states):
 mod,s,r,magic=profile(plane);b=bytearray(magic)
 for n,st in zip((s,mod.DEST,r),states):
  q=p/n
  if st:
   v=q.lstat();b.extend(struct.pack('<IIQQII',st,0,v.st_dev,v.st_ino,v.st_mode,v.st_uid))
  else:assert not q.exists();b.extend(bytes(32))
 return bytes(b)
def msg(tag,n):return (tag+' '+n+'\n').encode()
def token(q):s=q.stat();return struct.pack('<QQ',s.st_dev,s.st_ino)
def refuse(fn):
 try:fn()
 except (OSError,ValueError,KeyError,TypeError,EOFError):return True
 return False
class Filter(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint32)]
class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def deny(n):
 ins=[(0x20,0,0,4),(0x15,1,0,0xc000003e),(0x06,0,0,0x00050001),(0x20,0,0,0),(0x15,0,1,n),(0x06,0,0,0x00050001),(0x06,0,0,0x7fff0000)]
 v=(Filter*len(ins))(*(Filter(*x) for x in ins));p=Prog(len(ins),v);libc=C.CDLL(None,use_errno=True)
 if libc.prctl(38,1,0,0,0) or libc.prctl(22,2,C.byref(p),0,0):os._exit(77)
def probe(p,r,base,point,selector,member,want):
 exe=base/point;exe.write_bytes(layout(point));exe.chmod(0o755)
 q=r/member;original=q.read_bytes()
 a=os.open(p,os.O_DIRECTORY);b=os.open(r,os.O_DIRECTORY)
 try:
  assert (a,b)==(3,4)
  child=sp.Popen([exe,selector],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(a,b),env={})
  try:
   until=time.monotonic()+12
   while time.monotonic()<until:
    pid,st=os.waitpid(child.pid,os.WNOHANG|os.WUNTRACED)
    if pid:assert os.WIFSTOPPED(st),(point,st);break
    time.sleep(.005)
   else:raise AssertionError('probe did not stop '+point)
   q.write_bytes(bytes([original[0]^1])+original[1:]);child.send_signal(signal.SIGCONT)
   out,err=child.communicate(timeout=50)
   assert (child.returncode,out,err)==((0,want,b'') if want is not None else (1,b'',b'')),(point,child.returncode,out,err)
  finally:
   if child.poll() is None:child.kill();child.wait()
   q.write_bytes(original)
 finally:os.close(b);os.close(a)
def main(out):
 with tempfile.TemporaryDirectory(dir=ROOT,prefix='.r28q-native-') as td:
  base=pathlib.Path(td);r=base/'release';p=base/'admin';p.mkdir(mode=0o700);assemble(r)
  raw=verify(r);manifest=raw[MANIFEST];v=msg('VERIFIED',sha(manifest))
  cmd(p,r,'verify',v);cmd(p,r,'manifest',manifest);check('native-full-set-and-manifest')
  for args in ([],['verify','x'],['control'],['control-stage-extra'],['../../bin/sh']):cmd(p,r,args);check('exact-selector-'+repr(args))
  for n,e in sorted(catalog().items()):
   q=r/n;b=q.read_bytes();q.write_bytes(bytes([b[0]^1])+b[1:])
   cmd(p,r,'control-stage');assert not list(p.iterdir());q.write_bytes(b);check('mutated-member-refusal-'+n)
  q=r/MANIFEST;b=q.read_bytes()
  q.chmod(0o600);cmd(p,r,'verify');q.chmod(0o644);check('wrong-member-mode')
  q.unlink();cmd(p,r,'verify');q.write_bytes(b);q.chmod(0o644);check('missing-member')
  extra=r/'extra';extra.write_text('x');cmd(p,r,'verify');extra.unlink();check('extra-member')
  for kind in ('symlink','hardlink','fifo','directory'):
   q.unlink();outside=base/'outside';outside.write_bytes(b);outside.chmod(0o644)
   if kind=='symlink':q.symlink_to(outside)
   elif kind=='hardlink':os.link(outside,q)
   elif kind=='fifo':os.mkfifo(q,0o644)
   else:q.mkdir(mode=0o700)
   cmd(p,r,'verify');assert outside.read_bytes()==b
   if kind=='directory':q.rmdir()
   else:q.unlink()
   q.write_bytes(b);q.chmod(0o644);outside.unlink();check('unsafe-member-'+kind)
  for d in (p,r):
   d.chmod(0o755);cmd(p,r,'verify');d.chmod(0o700);check('nonprivate-'+d.name)
  cmd(r,r,'verify');cmd(base,r,'verify');cmd(r,base,'verify');check('same-and-nested-authorities-refused')
  ff=base/'regular';ff.write_text('x');cmd(p,ff,'verify',dirflags=False);cmd(ff,r,'verify',dirflags=False);check('non-directory-authorities')
  fd=os.open(r,os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  try:
   z=sp.run(['bash','-c','exec 3<"$1" 4<"$2"; exec "$3" verify','sh',p,r,EXE],capture_output=True,timeout=30);assert (z.returncode,z.stdout,z.stderr)==(1,b'',b'')
  finally:os.close(fd)
  check('release-exclusive-lock-refusal')
  for n in (436,5,257,73,217,262,17,319,91,72,292,322):
   cmd(p,r,'control-stage',pre=lambda:deny(n));assert not list(p.iterdir());check('syscall-denial-'+str(n))
  # Each of 26 fixed selectors exercised, including all recovery paths.
  for plane,(_,archive,h,m,_) in PLANES.items():
   mod,s,rn,magic=profile(plane);d=mod.DEST
   def run(c,want=None,data=b''):return cmd(p,r,plane+'-'+c,want,data)
   prior=snap(p)
   run('inspect',b'EMPTY\n');run('inventory',inventory(p,plane,[0,0,0]));check(plane+'-empty-inspect-inventory')
   run('admit',msg('ADMITTED',h),b'caller input ignored');assert snap(p)==prior;check(plane+'-sealed-archive-admit')
   run('publish');run('restore',data=b'x'*16);check(plane+'-empty-recovery-refused')
   run('stage',msg('STAGED',s));run('inspect',msg('OBSERVED_STAGE',s));run('inventory',inventory(p,plane,[1,0,0]));check(plane+'-stage-inspect-inventory')
   f,ds,_,_=mod.validate(raw[archive],h,m);mod.verify_installed(f,ds,p/s)
   tk=token(p/s);run('retain',data=b'0'*16);run('retain',b'RETAINED\n',tk);run('inventory',inventory(p,plane,[0,0,1]));check(plane+'-guarded-retain')
   run('restore',b'RESTORED\n',tk);run('publish',msg('PUBLISHED',d));run('inspect',msg('OBSERVED_PUBLISHED',d));run('inventory',inventory(p,plane,[0,1,0]));check(plane+'-restore-publish-inspect')
   run('sync-published',msg('SYNCED',d));run('stage');run('publish');mod.verify_installed(f,ds,p/d);check(plane+'-exact-sync-no-overwrite')
   assert all(snap(p)[n]==value for n,value in prior.items());check(plane+'-other-domains-preserved')
  check('all-selectors-covered',len(SELECTORS)==26)
  # Release-set verification is separate from installed-tree verification.
  q=p/P.DEST/'launch/host_launch.py';b=q.read_bytes();q.write_bytes(b+b'x')
  cmd(p,r,'launch-inspect');cmd(p,r,'verify',v);q.write_bytes(b);check('installed-mutation-refused-by-downstream')
  # Set corruption in one plane prevents changes in another.
  q=r/PLANES['overlay'][1];b=q.read_bytes();q.write_bytes(b[:-1]);before=snap(p);cmd(p,r,'control-sync-published');assert snap(p)==before;q.write_bytes(b);check('cross-plane-corruption-refuses-operation')
  for plane,(_,archive,h,m,_) in PLANES.items():
   mod,*_=profile(plane);shutil.rmtree(p/mod.DEST)
  probe(p,r,base,'after-set','control-stage','dbes-control-deploy',None);assert not list(p.iterdir());check('selected-tool-reread-after-set')
  probe(p,r,base,'after-tool-seal','control-stage','dbes-control-deploy',msg('STAGED',profile('control')[1]));check('sealed-tool-inplace-substitution')
  shutil.rmtree(p/profile('control')[1])
  probe(p,r,base,'after-archive-seal','control-stage',PLANES['control'][1],msg('STAGED',profile('control')[1]));check('sealed-archive-inplace-substitution')
  shutil.rmtree(p/profile('control')[1])
  # Statically linked release dispatcher and downstream deploys operate in a
  # no-lib/no-procfs chroot with only anchored authority descriptors.
  jail=base/'jail';jail.mkdir();(jail/EXE.name).write_bytes(EXE.read_bytes());(jail/EXE.name).chmod(0o755)
  iso=['unshare','-Urnpf','--kill-child','chroot',str(jail)]
  cmd(p,r,'verify',v,exe='/'+EXE.name,isol=iso);check('isolated-native-release-verify')
  for plane,(_,archive,h,m,_) in PLANES.items():
   mod,s,_,_=profile(plane)
   cmd(p,r,plane+'-stage',msg('STAGED',s),exe='/'+EXE.name,isol=iso);cmd(p,r,plane+'-publish',msg('PUBLISHED',mod.DEST),exe='/'+EXE.name,isol=iso)
   f,ds,_,_=mod.validate(raw[archive],h,m);mod.verify_installed(f,ds,p/mod.DEST);check('isolated-native-'+plane+'-publication')
  verify(r);check('release-remains-exact')
 report(out)
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
