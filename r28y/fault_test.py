"""External, restrictive seccomp fault injection only; never normal runtime."""
import ctypes as C,os,subprocess as sp,sys
from pathlib import Path
from supervisor_test import launch,finish,cleanup,D,E
class Filter(C.Structure):
 _fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint)]
class Prog(C.Structure):
 _fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def denial(n,arg=None):
 # Linux seccomp_data: nr +0, args[0] +16, args[1] +24.
 rows=[(0x20,0,0,0)]
 if arg is None:rows += [(0x15,0,1,n)]
 else:
  offset,value=arg;rows += [(0x15,0,3,n),(0x20,0,0,offset),(0x15,0,1,value)]
 rows += [(0x06,0,0,0x00050001),(0x06,0,0,0x7fff0000)]
 a=(Filter*len(rows))(*(Filter(*r) for r in rows));p=Prog(len(rows),a)
 c=C.CDLL(None,use_errno=True)
 def install():
  if c.prctl(38,1,0,0,0)!=0 or c.prctl(22,2,C.byref(p),0,0)!=0:os._exit(111)
 return install
def main(exe,report):
 rows=[]
 def ok(n):rows.append(n);print(n,flush=True)
 c=C.CDLL(None,use_errno=True);assert c.prctl(36,1,0,0,0)==0
 for args in ([],['summary'],['bogus','10'],['summary','0'],['summary','-1'],['summary','01'],['summary','3601'],['summary','999999999999'],['summary','1x'],['summary',''],['summary','1','extra']):
  p,a=launch(exe,argv=args)
  try:finish(p,1);assert a.recv(1)==b'';ok('usage refused '+repr(args))
  finally:cleanup(p,a)
 for name,n,arg,code in [('close_range',436,None,3),('signalfd4',289,None,3),('clock_gettime',228,None,3),('memfd_create',319,None,3),('seal add',72,(24,1033),3),('seal readback',72,(24,1034),3),('pipe2',293,None,3),('fork',57,None,3),('producer execveat',322,(16,5),5),('consumer execveat',322,(16,6),6),('report size admission',16,(24,0x541b),3),('splice publication',275,None,3)]:
  p=a=None
  try:
   p,a=launch(exe,preexec=denial(n,arg))
   if name in ('splice publication','report size admission'):
    D.setup(a);D.wm(a)
   finish(p,code)
   if name not in ('producer execveat','consumer execveat','splice publication','report size admission'):
    assert a.recv(1)==b'' # no producer connection bytes before setup failure
   ok('restrictive syscall denial '+name+' fails closed')
  finally:cleanup(p,a)
  try:os.waitpid(-1,os.WNOHANG)
  except ChildProcessError:pass
  else:raise AssertionError('fault left adopted descendant')
 Path(report).write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
