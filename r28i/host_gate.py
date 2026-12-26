"""Optional host transport; maps caller authority FDs and executes pinned native manager."""
import fcntl,hashlib,os,stat,subprocess,sys
from pathlib import Path
GATE=Path(__file__).resolve().with_name('dbes-author-active')
PIN='0e3decd5c091cfe5e08f8b1a2551a6ffd99975b72b24df20ee1172edb42fd596'
SIZE=65712
class GateError(ValueError):pass
def directory(path):
 fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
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
os.execve(fds[-1],['dbes-author-active',cmd],{})
"""
COMMANDS={'build-v1','build-v2','inspect','patch','receive','check-output','active-state','catalog-v1','catalog-v2','abi-core.md','abi-r23a-ABI.md','abi-r23a-DEPENDENCIES.md','abi-r26a.md','abi-r26b.md','abi-r26c.md','abi-r26d.md','abi-r26e.md','abi-r26f.md','abi-r26g.md','abi-catalog-inventory','abi-services'}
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
