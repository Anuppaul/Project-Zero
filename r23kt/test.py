"""External independent acceptance: frozen R23-B, FD native, C O0/O3."""
import csv,fcntl,os,pathlib,random,shutil,signal,stat,subprocess as sp,sys,tempfile,time
from catalog import *
from layout import layout
NATIVE=R/'verify-profile-fd';LEGACY=ROOT/'r23b/verify-profile';DIRS,FILES=catalog()
def make(p):
 p.mkdir(mode=0o700)
 for d in DIRS[1:]:(p/d).mkdir(mode=0o700)
 for n,(b,m) in FILES.items():q=p/n;q.write_bytes(b);q.chmod(m)
def snap(p):
 result={}
 for q in [p,*p.rglob('*')]:
  s=q.lstat();typ=stat.S_IFMT(s.st_mode)
  result[str(q.relative_to(p))]=(s.st_mode,s.st_uid,s.st_ino,s.st_nlink,s.st_mtime_ns,s.st_ctime_ns,q.read_bytes() if typ==stat.S_IFREG else os.readlink(q) if typ==stat.S_IFLNK else None)
 return result
def invoke(p,exe=NATIVE,args=(),fd=None,pre=None,root=None):
 own=p is not None and fd is None;fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY) if own else fd;dummy=None
 try:
  if fd is not None:
   try:os.fstat(3)
   except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  def setup():
   if fd is not None:os.dup2(fd,3,inheritable=True)
   if pre:pre()
  cmd=[str(exe),*map(str,args)]
  if root is not None:cmd=['/usr/bin/unshare','-Ur','/usr/sbin/chroot',str(root),*cmd]
  return sp.run(cmd,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}) if fd is not None else (),preexec_fn=setup,env={'PATH':'','LC_ALL':'C'},cwd='/tmp',timeout=15)
 finally:
  if own:os.close(fd)
  if dummy is not None:os.close(dummy)
def legacy(p):return sp.run([LEGACY,p],stdin=sp.DEVNULL,capture_output=True,env={'PATH':''},cwd='/tmp',timeout=15)
def check(r,want):assert (r.returncode,r.stdout,r.stderr)==(want,b'',b''),(r,want)
def stopped(p,e,action,extra=False):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None;extra_fd=None
 try:
  try:os.fstat(3)
  except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  if extra:
   extra_fd=fcntl.fcntl(fd,fcntl.F_DUPFD,100)
  c=sp.Popen([e],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}|({extra_fd} if extra else set())),preexec_fn=lambda:os.dup2(fd,3,inheritable=True),env={'PATH':''})
  try:
   end=time.monotonic()+10;pid=st=0
   while time.monotonic()<end:
    pid,st=os.waitpid(c.pid,os.WUNTRACED|os.WNOHANG)
    if pid:break
    time.sleep(.002)
   assert pid and os.WIFSTOPPED(st),(e,st)
   if extra:assert not pathlib.Path(f'/proc/{c.pid}/fd/{extra_fd}').exists()
   action()
   # Probe stops on each file, so run remaining checkpoints until process exits.
   c.send_signal(signal.SIGCONT);end=time.monotonic()+10
   while time.monotonic()<end:
    pid,st=os.waitpid(c.pid,os.WUNTRACED|os.WNOHANG)
    if pid:
     if os.WIFSTOPPED(st):c.send_signal(signal.SIGCONT)
     else:c.returncode=os.waitstatus_to_exitcode(st);break
    time.sleep(.002)
   assert c.returncode is not None;out,err=c.communicate(timeout=1);return c.returncode,out,err
  finally:
   if c.returncode is None:c.kill();c.wait(timeout=5)
 finally:
  os.close(fd)
  if dummy is not None:os.close(dummy)
  if extra_fd is not None:os.close(extra_fd)
def main(out,base):
 rows=[];exes=[NATIVE,base/'verify-c-O0',base/'verify-c-O3']
 def rec(label,impl='R23-B + native FD + C O0 + C O3'):rows.append((label,'pass',impl))
 def parity(p,label,want=0,old=True,fd=None,args=()):
  before=snap(p) if p else None
  if old:check(legacy(p),want)
  for e in exes:check(invoke(p,e,args,fd),want)
  if p:assert snap(p)==before,label
  rec(label,'R23-B + native FD + C O0 + C O3' if old else 'native FD + C O0 + C O3')
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td);p=t/'profile';make(p)
  assert sha(pin('r23b/verify-profile'))==PINS['r23b/verify-profile'][1]
  parity(p,'exact frozen profile')
  for e in exes:check(invoke(None,e),2)
  rec('missing FD3','native FD + C O0 + C O3')
  parity(p,'wrong arity',1,False,args=('extra',))
  fd=os.open(p,os.O_PATH|os.O_DIRECTORY)
  try:parity(p,'O_PATH root authority',0,False,fd)
  finally:os.close(fd)
  fd=os.open('/dev/null',os.O_RDONLY)
  try:parity(p,'regular FD3 rejected',2,False,fd)
  finally:os.close(fd)
  fd=os.open(p/'bin',os.O_RDONLY|os.O_DIRECTORY)
  try:parity(p,'wrong directory authority',2,False,fd)
  finally:os.close(fd)
  # FD authority is an object, not a path; old B rejects symlink root path, new accepts already-open root.
  alias=t/'alias';alias.symlink_to(p);check(legacy(alias),2)
  fd=os.open(alias,os.O_RDONLY|os.O_DIRECTORY)
  try:parity(p,'already-authorized FD despite symlink path provenance',0,False,fd)
  finally:os.close(fd)
  # Three byte locations per member plus length, mode, missing, link and type.
  for n,(b,m) in FILES.items():
   q=p/n
   for pos in sorted(set((0,len(b)//2,len(b)-1))):
    v=bytearray(b);v[pos]^=1;q.write_bytes(v);parity(p,n+' byte '+str(pos),2);q.write_bytes(b)
   for kind in ('short','long','mode','missing','symlink','hardlink','fifo','directory','same-count-replace'):
    if kind=='short':q.write_bytes(b[:-1])
    elif kind=='long':q.write_bytes(b+b'X')
    elif kind=='mode':q.chmod(m^0o100)
    elif kind=='missing':q.unlink()
    elif kind=='symlink':q.rename(t/'outside');q.symlink_to(t/'outside')
    elif kind=='hardlink':os.link(q,t/'outside')
    elif kind=='fifo':q.unlink();os.mkfifo(q)
    elif kind=='directory':q.unlink();q.mkdir()
    else:q.rename(q.with_name(q.name+'.unlisted'))
    parity(p,n+' '+kind,2)
    if kind=='symlink':q.unlink();(t/'outside').rename(q)
    elif kind=='hardlink':(t/'outside').unlink()
    elif kind=='directory':q.rmdir();q.write_bytes(b);q.chmod(m)
    elif kind=='fifo':q.unlink();q.write_bytes(b);q.chmod(m)
    elif kind=='same-count-replace':q.with_name(q.name+'.unlisted').rename(q)
    else:q.write_bytes(b);q.chmod(m)
  for n in DIRS:
   q=p/n;q.chmod(0o755);parity(p,'directory mode '+repr(n),2);q.chmod(0o700)
   extra=q/'extra';extra.write_bytes(b'x');parity(p,'directory count '+repr(n),2);extra.unlink()
   if n:
    q.rename(t/'outside-dir');q.symlink_to(t/'outside-dir');parity(p,'directory symlink '+n,2);q.unlink();(t/'outside-dir').rename(q)
    q.rename(t/'outside-dir');q.write_bytes(b'x');parity(p,'directory regular '+n,2);q.unlink();(t/'outside-dir').rename(q)
  rng=random.Random(23020)
  for i in range(64):
   n=list(FILES)[rng.randrange(len(FILES))];b,m=FILES[n];q=p/n
   v=bytearray(b);pos=rng.randrange(len(v));v[pos]^=1<<rng.randrange(8);q.write_bytes(v);parity(p,'random mutation '+str(i),2);q.write_bytes(b)
  parity(p,'exact after restorations')
  # Real mount-crossing fixture inside isolated namespace, same directory/file bound to itself.
  fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
  try:
   try:os.fstat(3)
   except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
   for target in (p/'bin',p/'profile.json'):
    script='set -eu; /usr/bin/mount --bind "$1" "$1"; exec 3<"$2"; shift 2; set +e; for e in "$@"; do "$e"; r=$?; [ "$r" = 2 ] || exit 99; done'
    # Legacy needs pathname argument, invoke separately with the same mount fixture.
    for e in exes:
     r=sp.run(['/usr/bin/unshare','-Urm','/bin/sh','-c',script,'sh',target,p,e],capture_output=True,timeout=10);check(r,0)
    r=sp.run(['/usr/bin/unshare','-Urm','/bin/sh','-c','set -eu; /usr/bin/mount --bind "$1" "$1"; set +e; "$2" "$3"; [ "$?" = 2 ]','sh',target,LEGACY,p],capture_output=True,timeout=10);check(r,0)
    rec('actual mount crossing '+target.name)
  finally:
   os.close(fd)
   if dummy is not None:os.close(dummy)
  parity(p,'mount namespace cleanup leaves original exact')
  # Clean chroot: profile and two verifier files, no /proc, no libraries, no source tree.
  jail=t/'jail';jail.mkdir(mode=0o700);profile=jail/'profile';make(profile)
  shutil.copy2(NATIVE,jail/'new');shutil.copy2(LEGACY,jail/'old')
  before=snap(profile);check(invoke(profile,'/new',root=jail),0)
  check(invoke(None,'/old',('/profile',),root=jail),2);assert snap(profile)==before
  rec('minimal chroot new passes frozen B fails without procfs','native FD + R23-B')
  q=profile/'profile.json';b,m=FILES['profile.json'];q.write_bytes(b+b'x');check(invoke(profile,'/new',root=jail),2);rec('minimal chroot corrupted profile refused','native FD')
  # Real stopped-process probes; no native runtime probe instructions in published binary.
  for phase,kind in [('preflight','replace'),('preflight','fifo'),('preflight','symlink'),('after-read','modify'),('after-read','replace'),('after-file','replace'),('before-directory-recheck','directory-change')]:
   e=t/'probe';e.write_bytes(layout(phase));e.chmod(0o755);q=p/'ABI.md';b,m=FILES['ABI.md']
   def action():
    if kind=='replace':q.rename(t/'old-file');q.write_bytes(b);q.chmod(m)
    elif kind=='fifo':q.rename(t/'old-file');os.mkfifo(q)
    elif kind=='symlink':q.rename(t/'old-file');q.symlink_to(t/'old-file')
    elif kind=='modify':
     old=q.stat();v=bytearray(b);v[0]^=1;q.write_bytes(v);os.utime(q,ns=(old.st_atime_ns,old.st_mtime_ns))
    else:(p/'bin'/'extra').write_bytes(b'X')
   assert stopped(p,e,action,extra=True)==(2,b'',b''),(phase,kind)
   if kind in ('replace','fifo','symlink'):q.unlink();(t/'old-file').rename(q)
   elif kind=='modify':q.write_bytes(b)
   else:(p/'bin'/'extra').unlink()
   rec('stopped race '+phase+' '+kind,'native probe')
  parity(p,'exact after race probes')
 with open(out,'w',newline='') as f:w=csv.writer(f);w.writerow(['case','status','implementations']);w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
