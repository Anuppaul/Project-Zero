"""Optional host transport to native sealed gateway. No executable byte generation."""
import fcntl,hashlib,os,stat,subprocess
from pathlib import Path
GATE=Path(__file__).resolve().with_name('dbes-host-gate')
PIN='9eda0552c4d9ccc3a2cef8678b64984757a81c2f7ff30aa2b33f61e554240a49'
SIZE=5913
class GateError(ValueError):pass
def directory(path):
 fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 s=os.fstat(fd)
 if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid() or stat.S_IMODE(s.st_mode)!=0o700:
  os.close(fd);raise GateError('private owned directory required')
 return fd
def sealed_gate():
 # Read bounded exact bytes, then execute only that snapshot. Host /proc is needed
 # for Python subprocess descriptor execution; gateway's native tool exec needs no /proc.
 fd=os.open(GATE,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  s=os.fstat(fd)
  if not stat.S_ISREG(s.st_mode) or s.st_size!=SIZE:raise GateError('gateway metadata mismatch')
  b=os.pread(fd,SIZE+1,0)
 finally:os.close(fd)
 if len(b)!=SIZE or hashlib.sha256(b).hexdigest()!=PIN:raise GateError('gateway identity mismatch')
 fd=os.memfd_create('pz-host-gate',0x13)
 try:
  with memoryview(b) as buf:
   pos=0
   while pos<len(buf):
    n=os.write(fd,buf[pos:])
    if n<=0:raise GateError('gateway write failure')
    pos+=n
  os.fchmod(fd,0o500);fcntl.fcntl(fd,1033,63)
  if fcntl.fcntl(fd,1034)!=63:raise GateError('gateway seal failure')
  return fd
 except BaseException:os.close(fd);raise
def run(root,cmd,data,out=None,timeout=15):
 if cmd not in ('inspect','patch','receive','build','decode') or (cmd in ('receive','decode'))!=(out is not None):raise GateError('invalid gateway command')
 fds=[]
 try:
  fds.append(directory(root));args=[cmd,str(fds[0])]
  if out is not None:fds.append(directory(out));args.append(str(fds[-1]))
  fds.append(sealed_gate())
  return subprocess.run([f'/proc/self/fd/{fds[-1]}',*args],input=data,pass_fds=tuple(fds),capture_output=True,timeout=timeout,env={})
 finally:
  for fd in reversed(fds):os.close(fd)
