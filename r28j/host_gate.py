"""Optional host transport; maps caller authority FDs and executes pinned native manager."""
import contextlib,fcntl,hashlib,os,stat,struct,subprocess,sys
from pathlib import Path
GATE=Path(__file__).resolve().with_name('dbes-author-lease')
PIN='58534f587eb131246ea539b02891a5f2bd0ed8675e675fd48b08ae56959a310a'
SIZE=65712
class GateError(ValueError):pass
def directory(path,dir_fd=None):
 fd=os.dup(path) if type(path) is int else os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=dir_fd)
 s=os.fstat(fd)
 if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid() or stat.S_IMODE(s.st_mode)!=0o700:
  os.close(fd);raise GateError('private owned directory required')
 return fd
def sealed_gate():
 fd=os.open(GATE,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  s=os.fstat(fd)
  if not stat.S_ISREG(s.st_mode) or s.st_size!=SIZE:raise GateError('gateway metadata mismatch')
  b=os.pread(fd,SIZE+1,0)
 finally:os.close(fd)
 if len(b)!=SIZE or hashlib.sha256(b).hexdigest()!=PIN:raise GateError('gateway identity mismatch')
 fd=os.memfd_create('pz-active-author',0x13)
 try:
  view=memoryview(b)
  while len(view):
   n=os.write(fd,view)
   if n<=0:raise GateError('gateway write failure')
   view=view[n:]
  os.fchmod(fd,0o500);fcntl.fcntl(fd,1033,63)
  if fcntl.fcntl(fd,1034)!=63:raise GateError('gateway seal failure')
  return fd
 except BaseException:os.close(fd);raise
# Spawn a fixed external descriptor-mapping helper, not preexec_fn in a
# potentially threaded MCP host. It performs no native instruction generation.
HELPER="""import os,sys
cmd=sys.argv[1];fds=list(map(int,sys.argv[2:]))
for target,source in enumerate(fds[:-1],3):os.dup2(source,target,inheritable=True)
os.execve(fds[-1],['dbes-author-lease',cmd],{})
"""
COMMANDS={'build-v1','build-v2','inspect','patch','receive','check-output','active-state','authority-snapshot','catalog-v1','catalog-v2','abi-core.md','abi-r23a-ABI.md','abi-r23a-DEPENDENCIES.md','abi-r26a.md','abi-r26b.md','abi-r26c.md','abi-r26d.md','abi-r26e.md','abi-r26f.md','abi-r26g.md','abi-catalog-inventory','abi-services'}
def run(parent,anchor,cmd,data=b'',out=None,timeout=30):
 if cmd not in COMMANDS or (cmd in ('receive','check-output'))!=(out is not None):raise GateError('invalid gateway command')
 fds=[];hi=[]
 try:
  fds.append(directory(parent));fds.append(directory(anchor))
  if out is not None:fds.append(directory(out))
  fds.append(sealed_gate())
  for fd in fds:hi.append(fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,10))
  return subprocess.run([sys.executable,'-I','-S','-B','-c',HELPER,cmd,*map(str,hi)],input=data,pass_fds=tuple(hi),capture_output=True,timeout=timeout,env={})
 finally:
  for fd in reversed(hi+fds):os.close(fd)

ROOT_NAME='project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64'
def identity(fd):
 s=os.fstat(fd);return s.st_dev,s.st_ino

@contextlib.contextmanager
def lease(parent,anchor):
 # The host holds shared cooperative locks on anchored descriptions for
 # the complete logical operation. All native subcalls reauthenticate on
 # separate descriptions of the very same parent and anchor, shared locks.
 fds=[]
 try:
  p=directory(parent);fds.append(p);a=directory(anchor);fds.append(a)
  if identity(p)==identity(a):raise GateError('authority must be distinct')
  for fd in (p,a):fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
  r=run(p,a,'authority-snapshot')
  if r.returncode or r.stderr or len(r.stdout)!=712 or r.stdout[:8]!=b'PZDBAC07' or r.stdout[216:224]!=b'PZDBKR04' or r.stdout[520:528]!=b'PZDBAN03':raise GateError('active signed snapshot refused')
  state=r.stdout[:216]
  root=directory(ROOT_NAME,dir_fd=p);fds.append(root)
  if identity(root)!=struct.unpack_from('<QQ',state,48):raise GateError('active inode mismatch')
  fcntl.flock(root,fcntl.LOCK_SH|fcntl.LOCK_NB)
  yield p,a,r.stdout
 finally:
  for fd in reversed(fds):os.close(fd)
