"""External Linux seccomp allowlist test: no filesystem mutation syscalls permitted."""
import ctypes as C,os,pathlib,subprocess as sp,tempfile
from test import N,make_stage,make_journal,write_state,invoke,R,target
class Filter(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint32)]
class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def install():
 # classic BPF load, jump eq, jump set, ret. Verify x86_64 arch and syscall numbers.
 LD,JEQ,JSET,RET=0x20,0x15,0x45,0x06
 ALLOW,DENY=0x7fff0000,0x00050000|1
 ins=[(LD,0,0,4),(JEQ,1,0,0xc000003e),(RET,0,0,DENY),(LD,0,0,0)]
 # openat: allow only read-only flags (no create/truncate/append/tmpfile).
 ins += [(JEQ,0,4,257),(LD,0,0,32),(JSET,0,1,0x400000|0x400|0x200|0x40|3),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 # write: stdout only.
 ins += [(JEQ,0,4,1),(LD,0,0,16),(JEQ,1,0,1),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 # fcntl: F_GETFD only.
 ins += [(JEQ,0,4,72),(LD,0,0,24),(JEQ,1,0,1),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 for n in (3,5,14,15,17,59,60,73,107,217,231,262,436):
  ins += [(JEQ,0,1,n),(RET,0,0,ALLOW)]
 ins.append((RET,0,0,DENY))
 arr=(Filter*len(ins))(*(Filter(*i) for i in ins));p=Prog(len(ins),arr);libc=C.CDLL(None,use_errno=True)
 if libc.prctl(38,1,0,0,0) or libc.prctl(22,2,C.byref(p),0,0):os._exit(77)
def main():
 with tempfile.TemporaryDirectory() as t:
  p=pathlib.Path(t);a=make_stage(p,1);b=make_stage(p,2);write_state(p,1,a.name);make_journal(p,3,1,0,a.name);make_journal(p,4,2,1,b.name)
  b.rename(p/target(b.name,1));q=make_stage(p,3);q.rename(p/target(q.name,1))
  expected=invoke(p).stdout;fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
  try:
   try:os.fstat(3)
   except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
   def pre():
    os.dup2(fd,3,inheritable=True);libc=C.CDLL(None,use_errno=True);install()
    # Prove blocked mutation and write-open on the disposable fixture, not just report equality.
    if libc.mkdir(b'/proc/self/fd/3/forbidden',0o700)!=-1 or C.get_errno()!=1:os._exit(78)
    if libc.openat(3,b'forbidden',os.O_CREAT|os.O_WRONLY,0o600)!=-1 or C.get_errno()!=1:os._exit(79)
   r=sp.run([N],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=pre,timeout=10)
   assert (r.returncode,r.stdout,r.stderr)==(0,expected,b''),(r.returncode,r.stderr)
   print('Seccomp allowlist: exact report, all filesystem mutation syscalls denied; openat read-only, write stdout only.')
  finally:
   os.close(fd)
   if dummy is not None:os.close(dummy)
if __name__=='__main__':main()
