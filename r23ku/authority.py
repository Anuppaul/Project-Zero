"""External syscall denial checks (Linux x86-64)."""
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
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td);(p/'keep').write_bytes(b'keep');before=tree(p,True)
 q=accept(p,invoke(p,NATIVE,pre=lambda:install((81,))));shutil.rmtree(q);assert tree(p,True)==before
 refuse(invoke(p,LEGACY,pre=lambda:install((81,))));assert tree(p,True)==before
 for n in (437,319,322,258,47):
  refuse(invoke(p,NATIVE,pre=lambda:install((n,))));assert tree(p,True)==before,n
print('7 syscall authority/denial checks passed')
