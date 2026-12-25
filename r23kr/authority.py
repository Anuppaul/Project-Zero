"""Targeted syscall denial probes; not a comprehensive sandbox."""
import ctypes as C,tempfile
from test import *
class Filter(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint32)]
class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def install(deny=(),readonly=False):
 LD,JEQ,JSET,RET=0x20,0x15,0x45,0x06;ALLOW,DENY=0x7fff0000,0x00050001
 ins=[(LD,0,0,4),(JEQ,1,0,0xc000003e),(RET,0,0,DENY),(LD,0,0,0)]
 if readonly:
  deny=(*deny,74,83,84,87,82,258,263,264,316,85,86,88,265,266,76,77,90,91,268,322,319)
  ins += [(JEQ,0,4,257),(LD,0,0,32),(JSET,0,1,0x400000|0x400|0x200|0x40|3),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 for n in deny:ins += [(JEQ,0,1,n),(RET,0,0,DENY)]
 ins.append((RET,0,0,ALLOW));arr=(Filter*len(ins))(*(Filter(*i) for i in ins));p=Prog(len(ins),arr);libc=C.CDLL(None,use_errno=True)
 if libc.prctl(38,1,0,0,0) or libc.prctl(22,2,C.byref(p),0,0):os._exit(77)
def main():
 with tempfile.TemporaryDirectory() as td:
  p=pathlib.Path(td);p.chmod(0o700);s=p/STAGE;exact(s);q=p/NAMES[2];tok=token(s);before=snap(p)
  def restricted():
   install(readonly=True);libc=C.CDLL(None,use_errno=True)
   assert libc.mkdirat(3,b'forbidden',0o700)==-1 and C.get_errno()==1
   assert libc.openat(3,b'forbidden',os.O_CREAT|os.O_WRONLY,0o600)==-1 and C.get_errno()==1
   assert libc.syscall(316,3,b'forbidden',3,b'other',1)==-1 and C.get_errno()==1
  check(invoke(p,NATIVE,['inventory'],pre=restricted),report(p,[1,0,0,0,0]));assert snap(p)==before
  check(invoke(p,NATIVE,['inventory'],pre=lambda:install((262,))),b'');assert snap(p)==before
  check(invoke(p,NATIVE,['inventory'],pre=lambda:install((17,))),report(p,[2,0,0,0,0]));assert snap(p)==before
  check(invoke(p,NATIVE,['retain-0'],tok,pre=lambda:install((316,))),b'');assert snap(p)==before
  check(invoke(p,NATIVE,['retain-0'],tok,pre=lambda:install((74,))),b'');assert q.exists() and not s.exists();assert token(q)==tok
  before=snap(p);check(invoke(p,NATIVE,['restore-0'],tok,pre=lambda:install((17,))),b'');assert snap(p)==before
  check(invoke(p,NATIVE,['restore-0'],tok,pre=lambda:install((316,))),b'');assert snap(p)==before
  check(invoke(p,NATIVE,['restore-0'],tok,pre=lambda:install((74,))),b'');assert s.exists() and not q.exists() and token(s)==tok
 print('8 syscall authority/denial checks passed')
if __name__=='__main__':main()
