"""Optional trusted host transport for detached verified native dispatch.
No native instruction generation or candidate execution.
"""
import contextlib,contextvars,fcntl,hashlib,os,stat,struct,subprocess,sys
from pathlib import Path
DEFAULT_GATE=Path(__file__).resolve().parent.parent/'r28l/dbes-control-run'
GATE=DEFAULT_GATE
PIN='972c55ad6dbcd9984b7f82af5c33958b9e195c247fbe387b8655aa6027b1d749'
SIZE=25357
CONTROL_NAME='project-zero-dbes-control-1.1.0-lab.1-linux-x86_64'
MANIFEST_PIN='f5051e35228122080bdbe66ae4dcc56154d776b3f2d72c2fedfa174e61968c58'
ROOT_NAME='project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64'
CONTROL=None
TX=contextvars.ContextVar('pz_verified_dispatch_transaction',default=None)
class GateError(ValueError):pass
def directory(path,dir_fd=None):
 flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
 fd=os.open('.',flags,dir_fd=path) if type(path) is int else os.open(path,flags,dir_fd=dir_fd)
 try:
  s=os.fstat(fd)
  if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid() or stat.S_IMODE(s.st_mode)!=0o700:raise GateError('private owned directory required')
  return fd
 except BaseException:os.close(fd);raise
def configure(control,dispatcher=None):
 global CONTROL,GATE
 path=Path(control).absolute();fd=directory(path);os.close(fd)
 CONTROL=path
 GATE=DEFAULT_GATE if dispatcher is None else Path(dispatcher).absolute()
def metadata(s):
 return s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns
def sealed_gate():
 fd=os.open(GATE,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  s=os.fstat(fd)
  if not stat.S_ISREG(s.st_mode) or s.st_size!=SIZE:raise GateError('dispatcher metadata mismatch')
  b=os.pread(fd,SIZE+1,0)
  if metadata(os.fstat(fd))!=metadata(s):raise GateError('dispatcher changed during read')
 finally:os.close(fd)
 if len(b)!=SIZE or hashlib.sha256(b).hexdigest()!=PIN:raise GateError('dispatcher identity mismatch')
 fd=os.memfd_create('pz-verified-dispatch',0x13)
 try:
  view=memoryview(b)
  while view:
   n=os.write(fd,view)
   if n<=0:raise GateError('dispatcher write failure')
   view=view[n:]
  os.fchmod(fd,0o500);fcntl.fcntl(fd,1033,63)
  if fcntl.fcntl(fd,1034)!=63:raise GateError('dispatcher seal failure')
  return fd
 except BaseException:os.close(fd);raise
HELPER="""import os,sys
cmd=sys.argv[1];fds=list(map(int,sys.argv[2:]))
for target,source in enumerate(fds[:-1],3):os.dup2(source,target,inheritable=True)
os.execve(fds[-1],['dbes-control-run',cmd],{})
"""
COMMANDS={'build-v1','build-v2','inspect','patch','receive','check-output','active-state','authority-snapshot','catalog-v1','catalog-v2','abi-core.md','abi-r23a-ABI.md','abi-r23a-DEPENDENCIES.md','abi-r26a.md','abi-r26b.md','abi-r26c.md','abi-r26d.md','abi-r26e.md','abi-r26f.md','abi-r26g.md','abi-catalog-inventory','abi-services'}
def identity(fd):
 s=os.fstat(fd);return s.st_dev,s.st_ino
def lock(fd):fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
def bound(parent,root,name):
 # Revalidate private directory and current parent-relative identity. The
 # pinned dispatcher additionally checks *all* installed members each call.
 check=directory(name,dir_fd=parent)
 try:
  if identity(check)!=identity(root):raise GateError('installation root rebound')
 finally:os.close(check)
def invoke(dispatch,selector,authorities,data=b'',timeout=30):
 hi=[]
 try:
  for fd in (*authorities,dispatch):hi.append(fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,10))
  return subprocess.run([sys.executable,'-I','-S','-B','-c',HELPER,selector,*map(str,hi)],input=data,pass_fds=tuple(hi),capture_output=True,timeout=timeout,env={})
 finally:
  for fd in reversed(hi):os.close(fd)
def current():
 tx=TX.get()
 if tx is None:raise GateError('verified dispatch transaction required')
 return tx
def checked_control(tx):
 c,cr,_,_,_,_=tx
 bound(c,cr,CONTROL_NAME)
def verify_control():
 tx=current();checked_control(tx)
 c,_,dispatch,p,_,root=tx
 if root is not None:bound(p,root,ROOT_NAME)
 r=invoke(dispatch,'verify',(c,))
 if (r.returncode,r.stdout,r.stderr)!=(0,('VERIFIED '+MANIFEST_PIN+'\n').encode(),b''):raise GateError('control verification refused')
 checked_control(tx)
 if root is not None:bound(p,root,ROOT_NAME)
def run(parent,anchor,cmd,data=b'',out=None,timeout=30):
 if cmd not in COMMANDS or (cmd in ('receive','check-output'))!=(out is not None):raise GateError('invalid gateway command')
 tx=current();c,cr,dispatch,p,a,root=tx
 if type(parent) is not int or type(anchor) is not int or identity(parent)!=identity(p) or identity(anchor)!=identity(a):raise GateError('transaction authority mismatch')
 checked_control(tx)
 if root is not None:bound(p,root,ROOT_NAME)
 fd=None
 try:
  if out is not None:fd=directory(out)
  r=invoke(dispatch,'author-'+cmd,(c,p,a) if fd is None else (c,p,a,fd),data,timeout)
  checked_control(tx)
  if root is not None:bound(p,root,ROOT_NAME)
  return r
 finally:
  if fd is not None:os.close(fd)
@contextlib.contextmanager
def lease(parent,anchor):
 if CONTROL is None or TX.get() is not None:raise GateError('control configuration or nested transaction')
 fds=[];token=None
 def own(fd):fds.append(fd);return fd
 try:
  c=own(directory(CONTROL));cr=own(directory(CONTROL_NAME,dir_fd=c))
  p=own(directory(parent));a=own(directory(anchor))
  if len({identity(x) for x in (c,cr,p,a)})!=4:raise GateError('authority alias')
  for fd in (c,cr,p,a):lock(fd)
  dispatch=own(sealed_gate())
  token=TX.set((c,cr,dispatch,p,a,None))
  r=run(p,a,'authority-snapshot')
  if r.returncode or r.stderr or len(r.stdout)!=712 or r.stdout[:8]!=b'PZDBAC07' or r.stdout[216:224]!=b'PZDBKR04' or r.stdout[520:528]!=b'PZDBAN03':raise GateError('active signed snapshot refused')
  state=r.stdout[:216];root=own(directory(ROOT_NAME,dir_fd=p))
  if identity(root)!=struct.unpack_from('<QQ',state,48):raise GateError('active inode mismatch')
  lock(root)
  TX.set((c,cr,dispatch,p,a,root))
  checked_control(current());bound(p,root,ROOT_NAME)
  yield p,a,r.stdout
 finally:
  if token is not None:TX.reset(token)
  for fd in reversed(fds):os.close(fd)
