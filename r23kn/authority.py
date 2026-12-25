"""External seccomp check: allow only read-only inspection + no-replace rename + fsync."""
import ctypes as C,os,pathlib,subprocess as sp,tempfile
from test import N,make_stage,snap,moved,ack,target,original
class Filter(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint32)]
class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def install(allow_mutation=True):
 LD,JEQ,JSET,RET=0x20,0x15,0x45,0x06;ALLOW,DENY=0x7fff0000,0x00050001
 ins=[(LD,0,0,4),(JEQ,1,0,0xc000003e),(RET,0,0,DENY),(LD,0,0,0)]
 ins += [(JEQ,0,4,257),(LD,0,0,32),(JSET,0,1,0x400000|0x400|0x200|0x40|3),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 ins += [(JEQ,0,4,1),(LD,0,0,16),(JEQ,1,0,1),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 ins += [(JEQ,0,4,72),(LD,0,0,24),(JEQ,1,0,1),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 # renameat2 only RENAME_NOREPLACE (arg4 flags, seccomp_data args start 16)
 if allow_mutation:ins += [(JEQ,0,4,316),(LD,0,0,48),(JEQ,1,0,1),(RET,0,0,DENY),(RET,0,0,ALLOW)]
 for n in (3,5,14,15,17,59,60,73,107,217,231,262,436)+((74,) if allow_mutation else ()):ins += [(JEQ,0,1,n),(RET,0,0,ALLOW)]
 ins.append((RET,0,0,DENY));arr=(Filter*len(ins))(*(Filter(*i) for i in ins));p=Prog(len(ins),arr);libc=C.CDLL(None,use_errno=True)
 if libc.prctl(38,1,0,0,0) or libc.prctl(22,2,C.byref(p),0,0):os._exit(77)
def main():
 with tempfile.TemporaryDirectory() as t:
  p=pathlib.Path(t);s=make_stage(p,1);q=p/target(s.name,0);s.rename(q);name=q.name;before=snap(p);fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
  try:
   try:os.fstat(3)
   except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
   def pre():
    os.dup2(fd,3,inheritable=True);libc=C.CDLL(None,use_errno=True);install()
    if libc.mkdir(b'/proc/self/fd/3/forbidden',0o700)!=-1 or C.get_errno()!=1:os._exit(78)
    if libc.openat(3,b'forbidden',os.O_CREAT|os.O_WRONLY,0o600)!=-1 or C.get_errno()!=1:os._exit(79)
    if libc.syscall(316,3,name.encode(),3,b'forbidden',0)!=-1 or C.get_errno()!=1:os._exit(80)
    if libc.syscall(263,3,b'forbidden',0)!=-1 or C.get_errno()!=1:os._exit(81)
   r=sp.run([N,'0',name],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=pre,timeout=10)
   assert (r.returncode,r.stdout,r.stderr)==(0,ack(name),b''),(r.returncode,r.stdout,r.stderr)
   moved(p,before,name)
   print('Seccomp allowlist: mkdir, writable open, overwrite rename and unlink denied; exact native no-replace restoration succeeded.')
   before_inspect=snap(p)
   def pre_readonly():
    os.dup2(fd,3,inheritable=True);libc=C.CDLL(None,use_errno=True);install(False)
    if libc.syscall(316,3,original(name).encode(),3,name.encode(),1)!=-1 or C.get_errno()!=1:os._exit(82)
    if libc.fsync(3)!=-1 or C.get_errno()!=1:os._exit(83)
   r=sp.run([N,'inspect',name],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=pre_readonly,timeout=10)
   assert (r.returncode,r.stdout,r.stderr)==(0,('OBSERVED_STAGE '+original(name)+'\n').encode(),b'') and snap(p)==before_inspect
   print('Independent inspect seccomp: even no-replace rename and fsync denied, exact observation and unchanged snapshot.')
  finally:
   os.close(fd)
   if dummy is not None:os.close(dummy)
if __name__=='__main__':main()
