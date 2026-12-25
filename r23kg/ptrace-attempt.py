"""External ptrace-based observation and real child termination on the production binary."""
import ctypes,csv,errno,fcntl,os,pathlib,signal,socket,subprocess as sp,sys,tempfile,time
from test import PACK,RAW,INDEX,NATIVE,receive,authority
R=pathlib.Path(__file__).resolve().parent
LIB=ctypes.CDLL(None,use_errno=True);LIB.ptrace.restype=ctypes.c_long
TRACEME,CONT,SETOPTIONS,GETEVENTMSG=0,7,0x4200,0x4201
TRACEFORK,TRACEEXEC,EXITKILL=2,16,0x100000
WALL=0x40000000
def ptrace(req,pid=0,addr=0,data=0):
 if LIB.ptrace(req,pid,ctypes.c_void_p(addr),data if not isinstance(data,int) else ctypes.c_void_p(data))==-1:
  e=ctypes.get_errno();raise OSError(e,os.strerror(e))
def traced(target=None,kill_parent=False):
 a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
 with a,b,tempfile.TemporaryFile() as f:
  f.write(PACK);f.seek(0)
  p=sp.Popen(NATIVE,stdin=f,stdout=b,stderr=sp.PIPE,preexec_fn=lambda:ptrace(TRACEME));b.close()
  root=p.pid;pid,status=os.waitpid(root,0);assert pid==root and os.WIFSTOPPED(status)
  ptrace(SETOPTIONS,root,0,TRACEFORK|TRACEEXEC|EXITKILL);ptrace(CONT,root)
  live={root};observed=[];childstatuses={};rootrc=None;killed=False;stop=time.monotonic()+15
  try:
   while live:
    assert time.monotonic()<stop,'trace timeout'
    try:pid,status=os.waitpid(-1,WALL|os.WNOHANG)
    except ChildProcessError:break
    if not pid:time.sleep(.0003);continue
    if os.WIFEXITED(status) or os.WIFSIGNALED(status):
     live.discard(pid)
     if pid==root:rootrc=os.waitstatus_to_exitcode(status);p.returncode=rootrc
     else:childstatuses[pid]=os.waitstatus_to_exitcode(status)
     continue
    assert os.WIFSTOPPED(status)
    event=status>>16
    if event==1:
     v=ctypes.c_ulong();ptrace(GETEVENTMSG,pid,0,ctypes.cast(ctypes.byref(v),ctypes.c_void_p));live.add(v.value)
    if event==4 and pid!=root:
     exe=os.readlink(f'/proc/{pid}/exe');name=exe.split('pz-kg-')[1].split(' ')[0];observed.append((pid,name))
     ex=os.open(f'/proc/{pid}/exe',os.O_RDONLY)
     try:assert fcntl.fcntl(ex,1034)==63 and (os.fstat(ex).st_mode&0o777)==0o500
     finally:os.close(ex)
     # No inherited executable, timer, parent socket or unrelated descriptors survive exec.
     assert {x.name for x in pathlib.Path(f'/proc/{pid}/fd').iterdir()}=={'0','1','2'}
     if name!='admit':
      fd=os.open(f'/proc/{pid}/fd/0',os.O_RDONLY)
      try:assert fcntl.fcntl(fd,1034)==63 and os.fstat(fd).st_size=={'consume':59326,'decode':41012,'index':194560}[name]
      finally:os.close(fd)
     if name==target:
      killed=True
      if kill_parent:os.kill(root,signal.SIGKILL)
      else:os.kill(pid,signal.SIGKILL)
      if not kill_parent:continue
    # New child SIGSTOP and trace events are not application signals.
    try:ptrace(CONT,pid,0,0)
    except OSError as e:assert e.errno==errno.ESRCH
  finally:
   for pid in live:
    try:os.kill(pid,signal.SIGKILL)
    except ProcessLookupError:pass
   if live:
    while True:
     try:os.waitpid(-1,WALL)
     except ChildProcessError:break
  err=p.stderr.read();p.stderr.close()
  index,fd=receive(a);assert err==b''
  if target is None:
   assert rootrc==0 and index==INDEX and fd is not None and len(observed)==4
   try:authority(fd)
   finally:os.close(fd)
   assert all(v==0 for v in childstatuses.values())
  else:
   assert killed and rootrc==(-9 if kill_parent else 1) and index==b'' and fd is None
   hit=[pid for pid,name in observed if name==target];assert len(hit)==1 and childstatuses.get(hit[0])==-9,(hit,childstatuses)
  return [name for _,name in observed],rootrc
def main(out):
 rows=[]
 for i in range(3):
  names,rc=traced();rows.append(('healthy trace',i,','.join(names),rc))
 for name in ('admit','consume','decode','index'):
  for i in range(3):
   names,rc=traced(name);rows.append(('kill '+name,i,','.join(names),rc))
 for i in range(3):
  names,rc=traced('admit',True);rows.append(('kill parent',i,','.join(names),rc))
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('scenario','trial','observed_children','parent_rc'));w.writerows(rows)
 print(len(rows),'ptrace trials passed (12 child kills, 3 parent kills, 3 healthy traces)')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
