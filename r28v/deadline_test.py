"""External deterministic peer fault/timing tests. Each worker owns its descriptor 3."""
import importlib.util,os,select,signal,socket,struct,subprocess as sp,sys,time,fcntl,concurrent.futures
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen_peer',R.parent/'r28t/peer_test.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
CASES=('cookie silent','cookie trickle','cookie full without EOF','setup silent','setup write backpressure','setup body stall','total startup bound','initial map stall','event frame trickle','mapping reply despite traffic','heartbeat silent','heartbeat valid twice','heartbeat wrong sequence','heartbeat malformed length','heartbeat invalid revert','heartbeat and mapping replies','heartbeat timeout despite traffic','draw backpressure','draw trickle','SIGINT cookie','SIGTERM setup','SIGINT idle','SIGTERM draw','inherited signal mask','stdout full bounded export')
def launch(exe,cookie=b'',small=False,prefill=False,stdout=sp.PIPE):
 a,b=socket.socketpair();a.settimeout(12)
 if small:b.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,4096)
 if prefill:
  b.setblocking(False)
  try:
   while True:b.send(b'x'*1024)
  except BlockingIOError:pass
  b.setblocking(True)
 try:keep=os.dup(3)
 except OSError:keep=None
 os.dup2(b.fileno(),3)
 try:p=sp.Popen(['chroot',str(exe.parent),'/'+exe.name,'fd'],stdin=sp.PIPE,stdout=stdout,stderr=sp.PIPE,pass_fds=(3,))
 finally:
  if keep is not None:os.dup2(keep,3);os.close(keep)
  elif b.fileno()!=3:os.close(3)
  b.close()
 if cookie is not None:p.stdin.write(cookie);p.stdin.close();p.stdin=None
 return p,a
def finish(p,code,start=None,lower=0,upper=12,output=b''):
 assert p.wait(timeout=upper)==code,('exit',p.returncode,code)
 if start is not None:
  elapsed=time.monotonic()-start;assert lower<=elapsed<=upper,('elapsed',elapsed,lower,upper)
 if p.stdout is not None:assert p.stdout.read()==output
 assert not p.stderr.read()
def setup(a,stage='full'):
 assert P.take(a,12)==bytes.fromhex('6c000b000000000000000000')
 if stage=='header':return
 P.fragment(a,P.setup());assert P.req(a)[0]==16
 if stage=='atom':return
 a.sendall(P.reply(1,value=80));assert P.req(a)[0]==16;a.sendall(P.reply(2,value=81))
 ops=[P.req(a) for _ in range(9)]
 assert [q[0] for q in ops]==[1,18,18,18,18,45,55,8,101]
 if stage=='map':return
 P.fragment(a,P.reply(11,1,248)+bytes(248*4))
def wm(a):
 e=bytearray(32);e[:2]=bytes([33,32]);struct.pack_into('<III',e,4,0x200001,80,81);a.sendall(e)
def mapping(a):
 e=bytearray(32);e[0]=34;e[4]=1;a.sendall(e)
def configure(a):
 P.configure(a,740,520)
def event(a,opcode=19):a.sendall(bytes([opcode])+bytes(31))
def heartbeat(a):
 q=P.req(a);assert q==bytes.fromhex('2b000100'),q
def no_data(a,seconds=.12):assert not select.select([a],[],[],seconds)[0]
def case(exe,name):
 p=a=None;rd=wr=None
 try:
  if name=='inherited signal mask':
   old=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGINT,signal.SIGTERM})
   try:p,a=launch(exe)
   finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
   P.take(a,12);p.send_signal(signal.SIGTERM);finish(p,143,time.monotonic(),0,2);return
  if name in ('cookie silent','cookie trickle','cookie full without EOF','SIGINT cookie'):
   p,a=launch(exe,None);t=time.monotonic()
   if name=='SIGINT cookie':time.sleep(.15);p.send_signal(signal.SIGINT);finish(p,130,time.monotonic(),0,2);return
   if name=='cookie full without EOF':p.stdin.write(bytes(16));p.stdin.flush()
   if name=='cookie trickle':
    for _ in range(4):p.stdin.write(b'x');p.stdin.flush();time.sleep(.6)
   finish(p,4,t,2.6,4.8);return
  if name=='stdout full bounded export':
   rd,wr=os.pipe();os.set_blocking(wr,False);count=0
   try:
    while True:count+=os.write(wr,b'z'*4096)
   except BlockingIOError:pass
   os.set_blocking(wr,True);p,a=launch(exe,stdout=wr);os.close(wr);wr=None;setup(a)
   e=bytearray(32);e[:2]=bytes([4,1]);struct.pack_into('<I',e,12,0x200001);struct.pack_into('<hh',e,24,255,302)
   t=time.monotonic();a.sendall(e);xs=P.draw(a);assert b'Export failed.' in xs[-1] and 2.6<=time.monotonic()-t<=4.8
   wm(a);finish(p,0);data=b''
   while True:
    part=os.read(rd,8192)
    if not part:break
    data+=part
   assert data==b'z'*count;return
  p,a=launch(exe,small=name in ('draw backpressure','draw trickle','SIGTERM draw','setup write backpressure'),prefill=name=='setup write backpressure')
  if name=='setup write backpressure':finish(p,4,time.monotonic(),2.5,4.8);return
  if name=='setup silent':
   setup(a,'header');finish(p,4,time.monotonic(),2.5,4.8);return
  if name=='setup body stall':
   P.take(a,12);a.sendall(P.setup()[:26]);finish(p,4,time.monotonic(),2.5,4.8);return
  if name=='total startup bound':
   P.take(a,12);t=time.monotonic();time.sleep(2.1);P.fragment(a,P.setup());assert P.req(a)[0]==16
   time.sleep(2.1);a.sendall(P.reply(1,value=80));assert P.req(a)[0]==16
   finish(p,4,t,4.5,6.5);return
  if name=='initial map stall':
   setup(a,'map');finish(p,4,time.monotonic(),2.5,4.8);return
  if name=='SIGTERM setup':
   setup(a,'header');p.send_signal(signal.SIGTERM);finish(p,143,time.monotonic(),0,2);return
  setup(a);t=time.monotonic()
  if name=='event frame trickle':
   for _ in range(4):a.sendall(b'\x13');time.sleep(.6)
   finish(p,4,t,2.6,4.8)
  elif name=='mapping reply despite traffic':
   mapping(a);assert P.req(a)[0]==101;t=time.monotonic()
   for _ in range(5):event(a);time.sleep(.48)
   finish(p,4,t,2.5,4.8)
  elif name=='heartbeat silent':
   heartbeat(a);assert 4.5<=time.monotonic()-t<=6.8
   finish(p,4,time.monotonic(),2.5,4.8)
  elif name=='heartbeat valid twice':
   heartbeat(a);assert 4.5<=time.monotonic()-t<=6.8;a.sendall(P.reply(12))
   t=time.monotonic();heartbeat(a);assert 4.5<=time.monotonic()-t<=6.8;a.sendall(P.reply(13));no_data(a);wm(a);finish(p,0)
  elif name=='heartbeat wrong sequence':
   heartbeat(a);a.sendall(P.reply(13));finish(p,3)
  elif name=='heartbeat malformed length':
   heartbeat(a);a.sendall(P.reply(12,0,1));finish(p,3)
  elif name=='heartbeat invalid revert':
   heartbeat(a);a.sendall(P.reply(12,3,0));finish(p,3)
  elif name=='heartbeat and mapping replies':
   heartbeat(a);mapping(a);assert P.req(a)[0]==101
   # Map reply sequence 13 arrives only after heartbeat reply sequence 12 on a real server.
   a.sendall(P.reply(12));P.fragment(a,P.reply(13,1,248)+bytes(248*4))
   wm(a);finish(p,0)
  elif name=='heartbeat timeout despite traffic':
   heartbeat(a);t=time.monotonic()
   for _ in range(5):event(a);time.sleep(.48)
   finish(p,4,t,2.5,4.8)
  elif name=='draw backpressure':
   configure(a);finish(p,4,t,2.5,4.8)
  elif name=='draw trickle':
   configure(a)
   for _ in range(5):P.req(a);time.sleep(.48)
   finish(p,4,t,2.5,4.8)
  elif name=='SIGINT idle':
   time.sleep(.15);p.send_signal(signal.SIGINT);finish(p,130,time.monotonic(),0,2)
  elif name=='SIGTERM draw':
   configure(a);time.sleep(.5);assert p.poll() is None;p.send_signal(signal.SIGTERM);finish(p,143,time.monotonic(),0,2)
  else:raise AssertionError(name)
 finally:
  if p is not None and p.poll() is None:p.kill();p.wait()
  if a is not None:a.close()
  for fd in (rd,wr):
   if fd is not None:os.close(fd)
def main(exe,report):
 def run(name):
  z=sp.run([sys.executable,'-B',__file__,'--case',str(exe),name],capture_output=True,text=True,timeout=28)
  assert z.returncode==0,(name,z.stdout,z.stderr)
  return 'native deadline/cancel '+name
 # Isolated worker processes, deterministic report order; no shared fd3 mutation.
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:rows=list(pool.map(run,CASES))
 for s in rows:print(s,flush=True)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':
 if sys.argv[1]=='--case':case(Path(sys.argv[2]).resolve(),sys.argv[3])
 else:main(*map(lambda x:Path(x).resolve(),sys.argv[1:]))
