"""External Linux x86-64 syscall tests: no path-open fallback or writes."""
import ctypes as C
from test import *
class Filter(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint32)]
class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def install(deny=(),allow=None):
 LD,JEQ,RET=0x20,0x15,0x06;ALLOW,DENY=0x7fff0000,0x00050001
 ins=[(LD,0,0,4),(JEQ,1,0,0xc000003e),(RET,0,0,DENY),(LD,0,0,0)]
 for n in deny:ins += [(JEQ,0,1,n),(RET,0,0,DENY)]
 if allow is not None:
  for n in allow:ins += [(JEQ,0,1,n),(RET,0,0,ALLOW)]
  ins.append((RET,0,0,DENY))
 else:ins.append((RET,0,0,ALLOW))
 arr=(Filter*len(ins))(*(Filter(*i) for i in ins));p=Prog(len(ins),arr);libc=C.CDLL(None,use_errno=True)
 if libc.prctl(38,1,0,0,0) or libc.prctl(22,2,C.byref(p),0,0):os._exit(77)
def main():
 with tempfile.TemporaryDirectory() as td:
  p=pathlib.Path(td)/'profile';make(p);before=snap(p)
  def restricted():
   # execve permits the external initial native launch; no conventional opens,
   # writes, network, subprocesses, readlink or getcwd are allowed.
   install(allow=(0,3,5,59,60,72,217,231,436,437))
   libc=C.CDLL(None,use_errno=True)
   assert libc.open(b'/dev/null',0)==-1 and C.get_errno()==1
   assert libc.mkdir(b'/forbidden',0o700)==-1 and C.get_errno()==1
   assert libc.write(1,b'forbidden',9)==-1 and C.get_errno()==1
  check(invoke(p,pre=restricted),0);assert snap(p)==before
  for n in (437,0,5,217,436,72):
   check(invoke(p,pre=lambda:install((n,))),2);assert snap(p)==before
 print('7 syscall authority/denial checks passed')
if __name__=='__main__':main()
