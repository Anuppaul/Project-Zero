"""Restrictive seccomp errno and process-crash injection; external tests only."""
import ctypes as C,os,signal,subprocess as sp,sys,tempfile,resource
from pathlib import Path
from publish_test import spawn,launch,finish,cleanup,resync,expect,nofile,D,E,envelope
# Reuse the prior external BPF shapes, with a TRAP variant to test crash boundaries.
class Filter(C.Structure):
 _fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint)]
class Prog(C.Structure):
 _fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def restrict(n,arg=None,trap=False):
 rows=[(0x20,0,0,0)]
 if arg is None:rows += [(0x15,0,1,n)]
 else:
  offset,value=arg;rows += [(0x15,0,3,n),(0x20,0,0,offset),(0x15,0,1,value)]
 rows += [(0x06,0,0,0x00030000 if trap else 0x00050001),(0x06,0,0,0x7fff0000)]
 a=(Filter*len(rows))(*(Filter(*r) for r in rows));p=Prog(len(rows),a);c=C.CDLL(None,use_errno=True)
 def install():
  resource.setrlimit(resource.RLIMIT_CORE,(0,0))
  if c.prctl(38,1,0,0,0)!=0 or c.prctl(22,2,C.byref(p),0,0)!=0:os._exit(111)
 return install
def main(exe,report):
 rows=[]
 def ok(n):rows.append(n);print(n,flush=True)
 c=C.CDLL(None,use_errno=True);assert c.prctl(36,1,0,0,0)==0
 with tempfile.TemporaryDirectory() as t:
  d=Path(t);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
  try:
   bad=[[],['summary','10'],['bad','10','report.json'],['summary','0','report.json'],['summary','3601','report.json'],['summary','01','report.json'],['summary','10',''],['summary','10','.'],['summary','10','..'],['summary','10','.hidden'],['summary','10','../escape'],['summary','10','/absolute'],['summary','10','a/b'],['summary','10','a b'],['summary','10','a\\b'],['summary','10','é'],['summary','10','a'*65],['resync','report.json',''],['resync','report.json','a'],['resync','report.json','gg'],['resync','report.json','FF'],['resync','report.json','00'*641]]
   for arg in bad:
    p,a=spawn(exe,arg,fd)
    try:finish(p,1);assert a.recv(1)==b'';nofile(d);ok('rejected argument '+repr(arg))
    finally:cleanup(p,a)
   # File temp fd is lowest free fd 0 after admitted child status; fd4 is directory.
   cases=[('tmpfile open',257,(32,0x490001),False,3,False),('fchmod',91,None,False,3,False),('anonymous file fsync',74,(16,0),False,3,False),('linkat',265,None,False,3,False),('directory fsync',74,(16,4),False,8,True),('file fsync crash',74,(16,0),True,-signal.SIGSYS,False),('linkat crash',265,None,True,-signal.SIGSYS,False),('directory fsync crash',74,(16,4),True,-signal.SIGSYS,True)]
   for name,n,arg,trap,code,visible in cases:
    p=a=None
    try:
     p,a=launch(exe,fd,preexec=restrict(n,arg,trap));D.setup(a);E.action(a);nofile(d);D.wm(a);finish(p,code)
     if visible:
      want=expect(d,[(0,0,0)]);q=d/'report.json';before=q.stat()
      resync(exe,fd,q.name,want.hex());after=q.stat();assert before.st_ino==after.st_ino and q.read_bytes()==want
      q.unlink();ok('restrictive '+name+' retains complete name; exact native resync')
     else:nofile(d);ok('restrictive '+name+' leaves no visible residue')
    finally:cleanup(p,a)
    try:os.waitpid(-1,os.WNOHANG)
    except ChildProcessError:pass
    else:raise AssertionError('fault leaked adopted child')
   # Recovery failure never replaces/changes existing bytes.
   q=d/'recovery';q.write_bytes(envelope(b'known'));q.chmod(0o600);before=q.stat()
   resync(exe,fd,q.name,envelope(b'known').hex(),8,preexec=restrict(74,(16,4)))
   assert q.read_bytes()==envelope(b'known') and q.stat().st_ino==before.st_ino;ok('resync directory fsync failure status 8 retains exact file')
   resync(exe,fd,q.name,envelope(b'known').hex());ok('repeat exact resync succeeds without replacement')
  finally:os.close(fd)
 Path(report).write_text('\n'.join(rows)+'\n');print(len(rows),'argument/fault groups',flush=True)
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))

