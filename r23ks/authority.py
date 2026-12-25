"""Targeted syscall-denial probes for wrapper/local consumers."""
import ctypes as C
from test import *
class Filter(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint32)]
class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def install(deny=(),seal=False):
 LD,JEQ,RET=0x20,0x15,0x06;ALLOW,DENY=0x7fff0000,0x00050001
 ins=[(LD,0,0,4),(JEQ,1,0,0xc000003e),(RET,0,0,DENY),(LD,0,0,0)]
 if seal:ins += [(JEQ,0,4,72),(LD,0,0,24),(JEQ,0,1,1033),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 for n in deny:ins += [(JEQ,0,1,n),(RET,0,0,DENY)]
 ins.append((RET,0,0,ALLOW));arr=(Filter*len(ins))(*(Filter(*i) for i in ins));p=Prog(len(ins),arr);libc=C.CDLL(None,use_errno=True)
 if libc.prctl(38,1,0,0,0) or libc.prctl(22,2,C.byref(p),0,0):os._exit(77)
def main():
 with tempfile.TemporaryDirectory() as td:
  p=pathlib.Path(td);p.chmod(0o700)
  for n in (319,91,322):
   check(run(p,NATIVE,['stage'],COMP,pre=lambda:install((n,))),None);assert not list(p.iterdir())
  check(run(p,NATIVE,['stage'],COMP,pre=lambda:install(seal=True)),None);assert not list(p.iterdir())
  b=fixture([1,0,2,1,0])
  def local():
   install((2,257,437,83,258,82,316,87,263,319,322,74))
   libc=C.CDLL(None,use_errno=True)
   assert libc.open(b'/dev/null',0)==-1 and C.get_errno()==1
   assert libc.syscall(319,b'forbidden',0)==-1 and C.get_errno()==1
  for cmd,data,want in [('version',b'',VERSION),('describe',b,describe(b)),('guard-stage',b,guard(b,0))]:check(run(None,NATIVE,[cmd],data,pre=local),want)
 print('7 syscall authority/denial checks passed')
if __name__=='__main__':main()
