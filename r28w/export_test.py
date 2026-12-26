"""External peer/sink oracle; no modification of the native process or syscall results."""
import importlib.util,os,socket,struct,subprocess as sp,sys,time,select,fcntl,tempfile,signal
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('deadline',R.parent/'r28v/deadline_test.py')
D=importlib.util.module_from_spec(spec);spec.loader.exec_module(D)
P=D.P
ROW=b'000001,000000,000000\n'
ZERO=b'000000,000000,000000\n'
def click(a,x=255,y=302):
 e=bytearray(32);e[:2]=bytes([4,1]);struct.pack_into('<I',e,12,0x200001);struct.pack_into('<hh',e,24,x,y);a.sendall(e)
def action(a,x=255,y=302,status=b'Exported CSV row.'):
 click(a,x,y);xs=P.draw(a);assert status in xs[-1],xs[-1]
def ready(fd):return bool(select.select([fd],[],[],.1)[0])
def exact(fd,n):
 out=b''
 while len(out)<n:
  assert select.select([fd],[],[],5)[0];part=os.read(fd,n-len(out));assert part;out+=part
 return out
def flags(fd):return fcntl.fcntl(fd,fcntl.F_GETFL)
def fill(fd):
 old=flags(fd);os.set_blocking(fd,False);n=0
 try:
  while True:n+=os.write(fd,b'z'*4096)
 except BlockingIOError:pass
 finally:fcntl.fcntl(fd,fcntl.F_SETFL,old)
 assert n>0;return n
def run(exe,name):
 p=a=None;owned=[];socks=[]
 def pipe():
  rd,wr=os.pipe();owned.extend([rd,wr]);return rd,wr
 def pair(kind=socket.SOCK_STREAM):
  x,y=socket.socketpair(type=kind);socks.extend([x,y]);return x.fileno(),y.fileno()
 def launch(out):
  nonlocal p,a
  p,a=D.launch(exe,stdout=out);D.setup(a)
 def closefd(fd):os.close(fd);owned.remove(fd)
 def close():
  D.wm(a);D.finish(p,0)
 try:
  if name=='display alias':
   a,b=socket.socketpair();socks.extend([b]);a.settimeout(5);before=flags(b.fileno())
   try:keep=os.dup(3)
   except OSError:keep=None
   os.dup2(b.fileno(),3)
   try:p=sp.Popen(['chroot',str(exe.parent),'/'+exe.name,'fd'],stdin=sp.PIPE,stdout=b.fileno(),stderr=sp.PIPE,pass_fds=(3,))
   finally:
    if keep is not None:os.dup2(keep,3);os.close(keep)
    elif b.fileno()!=3:os.close(3)
   p.stdin.close();p.stdin=None;D.setup(a);action(a,status=b'Export failed.');close();assert flags(b.fileno())==before;return
  if name in ('blocking pipe','nonblocking pipe','full pipe retry','full pipe cancel','broken pipe','read-only pipe'):
   rd,wr=pipe()
   if name=='nonblocking pipe':os.set_blocking(wr,False)
  elif name in ('blocking stream','nonblocking stream','full stream retry','full stream cancel','broken stream','datagram'):
   rd,wr=pair(socket.SOCK_DGRAM if name=='datagram' else socket.SOCK_STREAM)
   if name=='nonblocking stream':os.set_blocking(wr,False)
  elif name in ('regular file','character device'):
   if name=='regular file':
    t=tempfile.TemporaryFile();wr=t.fileno();t.write(b'sentinel');t.flush()
   else:wr=os.open('/dev/null',os.O_WRONLY);owned.append(wr)
   before=flags(wr);launch(wr);action(a,status=b'Export failed.');action(a,435,94,b'Export writes');close();assert flags(wr)==before
   if name=='regular file':t.seek(0);assert t.read()==b'sentinel';t.close()
   return
  else:raise AssertionError(name)
  if name=='broken pipe':closefd(rd)
  if name=='broken stream':socks[0].close()
  out=rd if name=='read-only pipe' else wr
  before=flags(out)
  if name.startswith('full '):count=fill(wr)
  launch(out)
  if name in ('broken pipe','broken stream','read-only pipe','datagram'):
   action(a,status=b'Export failed.');action(a,435,94,b'Export writes');close();assert flags(out)==before
   if name in ('read-only pipe','datagram'):assert not ready(rd)
   return
  if name.endswith('cancel'):
   click(a);time.sleep(.25);t=time.monotonic();p.send_signal(signal.SIGTERM);D.finish(p,143,t,0,2);assert exact(rd,count)==b'z'*count and not ready(rd);assert flags(wr)==before;return
  if name.endswith('retry'):
   t=time.monotonic();action(a,status=b'Export failed.');assert 2.6<=time.monotonic()-t<=4.8
   assert exact(rd,count)==b'z'*count and not ready(rd)
   action(a);assert exact(rd,21)==ZERO
  else:assert not ready(rd)
  action(a,435,94,b'Export writes');assert not ready(rd)
  action(a);assert exact(rd,21)==ROW
  action(a);assert exact(rd,21)==ROW
  action(a,80,302,b'Export writes');assert not ready(rd)
  action(a);assert exact(rd,21)==ZERO
  close();assert not ready(rd) and flags(wr)==before
 finally:
  if p and p.poll() is None:p.kill();p.wait()
  if a:a.close()
  for fd in owned:os.close(fd)
  for s in socks:s.close()
NAMES=('blocking pipe','nonblocking pipe','blocking stream','nonblocking stream','full pipe retry','full stream retry','full pipe cancel','full stream cancel','broken pipe','broken stream','read-only pipe','datagram','regular file','character device','display alias')
def progress(exe):
 vals=list(range(-2,25))+[-2147483648,2147483647]
 pairs=[(d,c) for d in vals for c in vals]
 payload=b''.join(struct.pack('<ii',d,c) for d,c in pairs)
 z=sp.run(['chroot',str(exe.parent),'/'+exe.name],input=payload,capture_output=True,timeout=10)
 want=[(c+d if 0<=c<=21 and 0<d<=21-c else -1,2 if c==0 else 1 if c==21 else 3) for d,c in pairs]
 assert z.returncode==0 and not z.stderr and list(struct.iter_unpack('<ii',z.stdout))==want
 for partial in range(1,8):
  z=sp.run(['chroot',str(exe.parent),'/'+exe.name],input=bytes(partial),capture_output=True,timeout=3);assert z.returncode==3 and not z.stdout and not z.stderr
 return len(pairs)
if __name__=='__main__':
 exe=Path(sys.argv[1]).resolve();dest=Path(sys.argv[2]);helper=exe.parent/'progress.elf'
 if len(sys.argv)>3:run(exe,sys.argv[3]);sys.exit()
 import concurrent.futures
 def task(n):
  z=sp.run([sys.executable,'-B',__file__,str(exe),str(dest),n],capture_output=True,timeout=25);assert z.returncode==0,(n,z.stdout,z.stderr);return n+' exact sink policy and unchanged borrowed flags'
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(task,NAMES))
 rows += [f'native shared byte progress and terminal oracle ({progress(helper)} input pairs)','native helper rejects all seven truncated input lengths']
 dest.write_text('\n'.join(rows)+'\n');print('\n'.join(rows),flush=True)
