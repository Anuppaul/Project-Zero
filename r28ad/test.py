"""External sink tests. Actual kernel transfer; seccomp can only deny a later call."""
import ctypes as C,importlib.util,os,select,socket,subprocess as sp,sys,tempfile,time
from contextlib import contextmanager
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r28x'))
from sinks import E,B
D=E.D
IDLE=b'Export writes';OK=b'Exported CSV row.';FAIL=b'Export failed.';PARTIAL=b'Partial CSV; further export disabled.'
class Filter(C.Structure):
 _fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint)]
class Prog(C.Structure):
 _fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def deny(n,fd_offset,length_offset):
 # x86-64 arch, syscall, destination fd=1, remaining request=14; EPERM only.
 rows=[(0x20,0,0,4),(0x15,0,7,0xc000003e),(0x20,0,0,0),(0x15,0,5,n),
       (0x20,0,0,fd_offset),(0x15,0,3,1),(0x20,0,0,length_offset),(0x15,0,1,14),
       (0x06,0,0,0x00050001),(0x06,0,0,0x7fff0000)]
 a=(Filter*len(rows))(*(Filter(*x) for x in rows));p=Prog(len(rows),a);c=C.CDLL(None,use_errno=True)
 def install():
  if c.prctl(38,1,0,0,0) or c.prctl(22,2,C.byref(p),0,0):os._exit(111)
 return install
@contextmanager
def child(exe,wr,restriction=None):
 if restriction is None:p,a=D.launch(exe,stdout=wr)
 else:
  a,b=socket.socketpair();a.settimeout(12)
  try:keep=os.dup(3)
  except OSError:keep=None
  os.dup2(b.fileno(),3)
  try:p=sp.Popen(['chroot',str(exe.parent),'/'+exe.name,'fd'],stdin=sp.PIPE,stdout=wr,stderr=sp.PIPE,pass_fds=(3,),preexec_fn=restriction)
  finally:
   if keep is not None:os.dup2(keep,3);os.close(keep)
   elif b.fileno()!=3:os.close(3)
   b.close()
  p.stdin.close();p.stdin=None
 try:
  D.setup(a);yield p,a
  D.wm(a);D.finish(p,0)
 finally:
  if p.poll() is None:p.kill();p.wait()
  a.close()
@contextmanager
def sink(kind):
 if kind=='pipe':
  rd,wr=os.pipe()
  try:yield rd,wr
  finally:os.close(rd);os.close(wr)
 elif kind=='FIFO':
  with tempfile.TemporaryDirectory() as t:
   path=Path(t)/'fifo';os.mkfifo(path,0o600)
   rd=os.open(path,os.O_RDONLY|os.O_NONBLOCK);wr=os.open(path,os.O_WRONLY|os.O_NONBLOCK)
   try:yield rd,wr
   finally:os.close(rd);os.close(wr)
 elif kind=='UNIX':
  x,y=socket.socketpair()
  with x,y:yield x.fileno(),y.fileno()
 else:
  family,host=(socket.AF_INET,'127.0.0.1') if kind=='IPv4' else (socket.AF_INET6,'::1')
  with socket.socket(family,socket.SOCK_STREAM) as listener:
   listener.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,4096)
   listener.bind((host,0));listener.listen(1)
   with socket.socket(family,socket.SOCK_STREAM) as out:
    out.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,4096);out.connect(listener.getsockname())
    with listener.accept()[0] as peer:yield peer.fileno(),out.fileno()
def fill_stable(wr):
 old=E.flags(wr);os.set_blocking(wr,False);n=0;start=last=time.monotonic()
 try:
  while time.monotonic()-last<.65:
   assert time.monotonic()-start<5 and n<2**20
   try:
    k=os.write(wr,b'z'*4096);assert k>0;n+=k;last=time.monotonic()
   except BlockingIOError:time.sleep(.02)
  assert n and not select.select([],[wr],[],0)[1]
 finally:import fcntl;fcntl.fcntl(wr,fcntl.F_SETFL,old)
 return n
def pressure(exe,kind,delayed):
 with sink(kind) as (rd,wr):
  old=E.flags(wr);n=fill_stable(wr)
  with child(exe,wr) as (_,a):
   E.action(a,435,94,IDLE)
   assert not select.select([],[wr],[],0)[1]
   t=time.monotonic()
   if delayed:
    E.click(a);time.sleep(.35)
    # No redraw until sink progress; then release exact previous bytes.
    assert not select.select([a],[],[],0)[0]
    assert E.exact(rd,n)==b'z'*n
    assert OK in E.P.draw(a)[-1]
    assert .3<=time.monotonic()-t<4.8
    assert E.exact(rd,21)==E.ROW
   else:
    E.action(a,status=FAIL);assert 2.6<=time.monotonic()-t<=4.8
    assert E.exact(rd,n)==b'z'*n and not E.ready(rd)
    E.action(a);assert E.exact(rd,21)==E.ROW
   assert not E.ready(rd)
   E.action(a,80,302,IDLE);E.action(a);assert E.exact(rd,21)==E.ZERO and not E.ready(rd)
  assert E.flags(wr)==old and not E.ready(rd)
def probe(exe,kind,failed):
 pipe=kind in ('pipe','FIFO')
 restriction=deny(275,32,48) if pipe else deny(44,16,32)
 with sink(kind) as (rd,wr):
  old=E.flags(wr)
  with child(exe,wr,restriction if failed else None) as (_,a):
   E.action(a,435,94,IDLE)
   E.action(a,status=PARTIAL if failed else OK)
   assert E.exact(rd,7 if failed else 21)==(E.ROW[:7] if failed else E.ROW)
   assert not E.ready(rd)
   if failed:
    E.action(a,435,154,PARTIAL);E.action(a,status=PARTIAL)
    E.action(a,80,302,PARTIAL);D.configure(a);assert PARTIAL in E.P.draw(a)[-1]
    E.action(a,355,382,PARTIAL);assert not E.ready(rd)
   else:
    E.action(a);assert E.exact(rd,21)==E.ROW
    E.action(a,80,302,IDLE);E.action(a);assert E.exact(rd,21)==E.ZERO and not E.ready(rd)
  assert E.flags(wr)==old and not E.ready(rd)
def main(exe,variant,report):
 B.setup_loopback();rows=[]
 def ok(msg):rows.append(msg);print(msg,flush=True)
 for kind in ('FIFO','IPv4','IPv6'):
  for delayed in (False,True):
   pressure(exe,kind,delayed);ok(kind+(' frozen delayed-drain exact row' if delayed else ' frozen deadline no partial row and retry'))
 for kind in ('pipe','FIFO','UNIX','IPv4','IPv6'):
  for failed in (False,True):
   probe(variant,kind,failed);ok(kind+(' probe actual 7-byte prefix then denied continuation; latch survives reset and resize' if failed else ' probe split requests reconstruct exact repeated rows'))
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
