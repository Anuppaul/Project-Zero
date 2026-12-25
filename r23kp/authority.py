"""External seccomp test: native verifier may only read exact kit and write stdout."""
import ctypes as C,os,pathlib,subprocess as sp,tempfile
from test import N,snap,ACK
from pack import build,extract_verified
class Filter(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint32)]
class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def install():
 LD,JEQ,JSET,RET=0x20,0x15,0x45,0x06;ALLOW,DENY=0x7fff0000,0x00050001
 ins=[(LD,0,0,4),(JEQ,1,0,0xc000003e),(RET,0,0,DENY),(LD,0,0,0)]
 ins += [(JEQ,0,4,257),(LD,0,0,32),(JSET,0,1,0x400000|0x400|0x200|0x40|3),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 ins += [(JEQ,0,4,1),(LD,0,0,16),(JEQ,1,0,1),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 ins += [(JEQ,0,4,72),(LD,0,0,24),(JEQ,1,0,1),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 for n in (3,5,14,15,17,59,60,73,107,217,231,262,436):ins += [(JEQ,0,1,n),(RET,0,0,ALLOW)]
 ins.append((RET,0,0,DENY));arr=(Filter*len(ins))(*(Filter(*i) for i in ins));p=Prog(len(ins),arr);libc=C.CDLL(None,use_errno=True)
 if libc.prctl(38,1,0,0,0) or libc.prctl(22,2,C.byref(p),0,0):os._exit(77)
def main():
 with tempfile.TemporaryDirectory() as td:
  p=pathlib.Path(td)/'kit';extract_verified(*build(),p);before=snap(p);fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
  try:
   try:os.fstat(3)
   except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
   def pre():
    os.dup2(fd,3,inheritable=True);libc=C.CDLL(None,use_errno=True);install()
    if libc.mkdir(b'/proc/self/fd/3/forbidden',0o700)!=-1 or C.get_errno()!=1:os._exit(78)
    if libc.openat(3,b'forbidden',os.O_CREAT|os.O_WRONLY,0o600)!=-1 or C.get_errno()!=1:os._exit(79)
    if libc.syscall(316,3,b'forbidden',3,b'unwanted',1)!=-1 or C.get_errno()!=1:os._exit(80)
   r=sp.run([N],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=pre,timeout=10)
   assert (r.returncode,r.stdout,r.stderr)==(0,ACK,b'') and snap(p)==before,(r.returncode,r.stderr)
   print('Native installed verifier seccomp: read-only file opens, stdout only; mkdir, writable open, rename denied.')
  finally:
   os.close(fd)
   if dummy is not None:os.close(dummy)
if __name__=='__main__':main()
