"""Actual native service and real Unix-domain connections; independent wire oracle."""
import pathlib,sys,os,socket,subprocess as sp,tempfile,time,signal,struct,concurrent.futures,array
R=pathlib.Path(__file__).resolve().parent;Q=R.parent/'r22q';C=R.parent/'r22r';D=R.parent/'r22r2'
sys.path.insert(0,str(Q));import vectors as v
T=[v.transition(1,0xffffffff,0)]+[v.transition(i,i%2,1-i%2) for i in range(2,8)]
A=[[v.advance(d,r) for r in T] for d in (0,1)]
checks=0
MODE=sys.argv[1] if len(sys.argv)>1 else 'handoff'
class Handoff:
 def __init__(self,passcred=True):
  self.s,self.b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
  if passcred:self.s.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
 def fileno(self):return self.s.fileno()
 def close(self):self.s.close();self.b.close()
 def send(self,fds,marker=b'C'):
  ancillary=[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',fds))] if fds else []
  self.b.sendmsg([marker],ancillary)
 def connect(self):
  a,b=socket.socketpair();self.send([a.fileno()]);a.close();return b

def ck(c,msg):
 global checks
 assert c,msg
 checks+=1
def root(t,name):
 d=t/name;d.mkdir(mode=0o700);return d,os.open(d,os.O_DIRECTORY)
def make_listener(path):
 s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.bind(str(path));s.listen(32);return s
def start(s,fd,dep=0,uid=None,key=v.SERVER_SK,preexec=None,advance_uid=None,broker=None,binary=None):
 args=[binary if binary is not None else R/('authority-handoff' if MODE=='handoff' else 'authority-service'),str(s.fileno()),str(fd),'ab'[dep],str(os.getuid() if uid is None else uid),str((os.getuid() if uid is None else uid) if advance_uid is None else advance_uid)]
 if MODE=='handoff':args.extend(map(str,broker if broker is not None else (os.getpid(),os.geteuid(),os.getegid())))
 p=sp.Popen(args,pass_fds=(s.fileno(),fd),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,preexec_fn=preexec)
 try:p.stdin.write(key);p.stdin.close()
 except BrokenPipeError:pass
 return p
def connect(path):
 if isinstance(path,Handoff):return path.connect()
 s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.connect(str(path));return s
def recv(s):
 s.settimeout(10);out=b''
 try:
  while x:=s.recv(8192):out+=x
 except ConnectionResetError:
  if out:raise
 return out
def transact(path,dep=0,op='q',ticket=b'',code=0,record=b'',cachefd=None):
 with connect(path) as s:
  args=[Q/'client',str(s.fileno()),'ab'[dep],op] if cachefd is None else [C/'cache',str(s.fileno()),str(cachefd),'ab'[dep],op]
  fds=(s.fileno(),) if cachefd is None else (s.fileno(),cachefd)
  p=sp.run(args,pass_fds=fds,input=ticket,capture_output=True,timeout=10)
 ck((p.returncode,p.stdout,p.stderr)==(code,record,b''),(p.returncode,code,len(p.stdout),p.stderr))
def request(path,request):
 with connect(path) as s:
  try:s.sendall(request);s.shutdown(socket.SHUT_WR);return recv(s)
  except (BrokenPipeError,ConnectionResetError):return b''
def valid(path,dep,nonce,record,status=0):
 reply=request(path,v.query(dep,nonce));ck(reply==v.response(dep,nonce,status,record),'exact signed wire')
def finish(p,code=0,sig=signal.SIGTERM):
 if p.poll() is None and sig:p.send_signal(sig)
 rc=p.wait(timeout=8);ck((rc,p.stdout.read(),p.stderr.read())==(code,b'',b''),('service exit',rc,code))
def children(p):
 out=[]
 for d in pathlib.Path('/proc').glob('[0-9]*'):
  try:parent=next(int(l.split()[1]) for l in (d/'status').read_text().splitlines() if l.startswith('PPid:'))
  except (OSError,StopIteration):continue
  if parent==p.pid:out.append(int(d.name))
 return out
def wait_child(p,timeout=3):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  c=children(p)
  if c:return c[0]
  time.sleep(.005)
 raise AssertionError('no child')
def stop_child(p):
 k=wait_child(p);os.kill(k,signal.SIGSTOP)
 end=time.monotonic()+1
 while time.monotonic()<end:
  try:
   status=pathlib.Path(f'/proc/{k}/status').read_text()
   if any(l.startswith('State:') and l.split()[1]=='T' for l in status.splitlines()):return k
  except FileNotFoundError:break
  time.sleep(.002)
 raise AssertionError('target worker did not stop')
def fdsize(p):
 try:return len(list(pathlib.Path(f'/proc/{p.pid}/fd').iterdir()))
 except PermissionError:return next(int(l.split()[1]) for l in pathlib.Path(f'/proc/{p.pid}/status').read_text().splitlines() if l.startswith('FDSize:'))
def idle(p,timeout=8):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  if not children(p):return
  time.sleep(.005)
 raise AssertionError('child not reaped')
def app(path,cfd,minor):
 with connect(path) as s:
  b=b'abc'*100
  p=sp.run([D/'exchange',str(s.fileno()),str(cfd),'a'],input=struct.pack('<Q',len(b))+b,pass_fds=(s.fileno(),cfd),capture_output=True,timeout=10)
  h=14695981039346656037
  for x in b:h=((h^x)*1099511628211)&0xffffffffffffffff
  ck((p.returncode,p.stdout,p.stderr)==(0,struct.pack('<QQ',len(b),h)+b,b''),'exchange receipt')
 with connect(path) as s:
  a,b=socket.socketpair();p=sp.Popen([D/'ping',str(s.fileno()),str(cfd),'a',str(a.fileno())],pass_fds=(s.fileno(),cfd,a.fileno()),stdout=sp.PIPE,stderr=sp.PIPE);a.close()
  with b:
   b.settimeout(7);body=b'PZ-PING-1';h=14695981039346656037
   for x in body:h=((h^x)*1099511628211)&0xffffffffffffffff
   ck(recv(b)==b'PZE1\x01\x01\x00\x00'+struct.pack('<Q',len(body))+body,'ping frame')
   b.sendall(b'PZE1\x01\x02\x00\x00'+struct.pack('<QQ',len(body),h));b.shutdown(socket.SHUT_WR)
  out,err=p.communicate(timeout=7);ck((p.returncode,out,err)==(0,struct.pack('<IQ',minor,h),b''),'ping receipt')
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp);ad,afd=root(t,'authority');cd,cfd=root(t,'cache');path=Handoff() if MODE=='handoff' else t/'authority.sock';ls=path if MODE=='handoff' else make_listener(path)
  p=start(ls,afd)
  try:
   transact(path,code=2);idle(p);base_fds=fdsize(p);print('descriptor observation baseline',base_fds)
   for i in range(len(T)):
    transact(path,op='a',ticket=A[0][i],record=T[i],cachefd=cfd)
    ck((ad/'active.pkg').read_bytes()==A[0][i] and (cd/'cache.pkg').read_bytes()==T[i],'exact state')
    transact(path,op='a',ticket=A[0][i],code=3,record=T[i]);transact(path,record=T[i])
    app(path,cfd,0 if i==0 else i%2)
   for i in range(100):valid(path,0,i.to_bytes(32,'little'),T[-1])
   idle(p);ck(fdsize(p)==base_fds,'no FD growth')
   print('PASS',checks,'native progression, 100 repeated connections, R1/R2 applications')
   n=checks
   if MODE=='handoff':
    # Malformed SCM_RIGHTS packets, surplus descriptors and wrong FD types.
    for count in (0,1,2,3,8):
     pairs=[socket.socketpair() for _ in range(count)]
     path.send([a.fileno() for a,b in pairs],b'X' if count==1 else b'C')
     for a,b in pairs:
      a.close();b.settimeout(7);ck(recv(b)==b'','invalid rights closed');b.close()
    path.send([afd]);valid(path,0,bytes(32),T[-1])
    a,b=socket.socketpair();a.setblocking(False);path.send([a.fileno()]);a.close()
    with b: b.settimeout(7);ck(recv(b)==b'','nonblocking FD rejected')
    valid(path,0,bytes(32),T[-1])
   # Concurrent queued connections: service serializes, all return authenticated reply.
   with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    replies=list(pool.map(lambda i:request(path,v.query(0,i.to_bytes(32,'little'))),range(100,140)))
   for i,r in enumerate(replies,100):ck(r==v.response(0,i.to_bytes(32,'little'),0,T[-1]),'queued exact reply')
   for bad in (b'',b'x',v.query(1,bytes(32)),v.query(0,bytes(32))+b'x',v.query(0,bytes(32))[:-1],A[1][0]+bytes(32),A[0][0][:-1]+bytes(32)):
    ck(request(path,bad)==b'','malformed no response');valid(path,0,bytes(32),T[-1])
   # Kill active worker before any complete request; recover.
   idle(p)
   with connect(path) as s:
    s.sendall(b'x');k=wait_child(p);os.kill(k,signal.SIGKILL);ck(recv(s)==b'','worker killed')
   idle(p);valid(path,0,bytes(32),T[-1])
   # Worker timeout, parent remains available.
   with connect(path) as s:
    start_at=time.monotonic();s.sendall(b'x');ck(recv(s)==b'','worker deadline');elapsed=time.monotonic()-start_at
    ck(4.5<=elapsed<=6.5,('worker time',elapsed))
   idle(p);valid(path,0,bytes(32),T[-1])
   # Stopped worker cannot process alarm; supervisor independently kills/reaps after ~6s.
   idle(p)
   with connect(path) as s:
    start_at=time.monotonic();s.sendall(b'x');k=stop_child(p);ck(recv(s)==b'','supervisor deadline');elapsed=time.monotonic()-start_at
    ck(5.5<=elapsed<=7.5,('supervisor time',elapsed))
   idle(p);valid(path,0,bytes(32),T[-1])
   # Lost reply: client closes after valid next ticket; new query sees exact state.
   nextrec=v.transition(8,0,1);ticket=v.advance(0,nextrec)
   with connect(path) as s:s.sendall(ticket+bytes(32));s.shutdown(socket.SHUT_WR)
   # Serial queued fresh query follows worker commit.
   valid(path,0,bytes([1])*32,nextrec);ck((ad/'active.pkg').read_bytes()==ticket,'lost ACK state')
   idle(p);ck(fdsize(p)==base_fds,'post-failure descriptor stability')
   # Terminating parent while a worker is stopped must reap it, not leave orphan.
   with connect(path) as s:
    s.sendall(b'x');k=stop_child(p);finish(p);ck(recv(s)==b'','shutdown closes peer')
    ck(not pathlib.Path(f'/proc/{k}').exists(),'child reaped before exit')
   print('PASS',checks-n,'queue, malformed, loss, timeout and shutdown checks')
  finally:
   if p.poll() is None:finish(p)
  n=checks
  # Actual SO_PEERCRED mismatch: caller's real UID vs configured unequal UID.
  p=start(ls,afd,uid=(os.getuid()+1)%4294967295)
  try:
   for i in range(20):ck(request(path,v.query(0,bytes(32)))==b'','peer denied')
   ck(children(p)==[],'unauthorized never spawns')
  finally:finish(p,sig=signal.SIGINT)
  # Startup key mismatch including corrupted seed with correct public half.
  for k in (b'',v.SERVER_SK[:-1],v.SERVER_SK+b'x',v.AUTH_PUB+v.SERVER_PUB,v.SERVER_SK[:32]+v.AUTH_PUB):
   p=start(ls,afd,key=k);ck((p.wait(timeout=7),p.stdout.read(),p.stderr.read())==(4,b'',b''),'invalid key')
  for uid in ('-1','4294967295','4294967296','x',''):
   p=start(ls,afd,uid=uid);ck(p.wait(timeout=7)==1,'invalid UID')
  a,b=socket.socketpair();dg,dgpeer=socket.socketpair(socket.AF_UNIX,socket.SOCK_DGRAM)
  for bad in (a,dg):
   # Descriptor wrong domain/type/listening.
   p=start(bad,afd);ck(p.wait(timeout=7)==4,'bad listener');bad.close()
  b.close();dgpeer.close()
  ad.chmod(0o755);p=start(ls,afd);ck(p.wait(timeout=7)==4,'bad root');ad.chmod(0o700)
  # Restart same listening FD and state with inherited ignored signals; native reset.
  def ignored():
   for s in (signal.SIGINT,signal.SIGTERM,signal.SIGCHLD):signal.signal(s,signal.SIG_IGN)
  p=start(ls,afd,preexec=ignored);valid(path,0,bytes(32),nextrec);finish(p,sig=signal.SIGINT)
  # Independent B config with separate state, Pin/peer same.
  bd,bfd=root(t,'authority-b');p=start(ls,bfd,1)
  transact(path,1,op='a',ticket=A[1][0],record=T[0]);valid(path,1,bytes(32),T[0]);ck((bd/'active.pkg').read_bytes()==A[1][0],'B exact state');finish(p)
  if MODE=='handoff':
   # EOF from trusted broker is deterministic idle shutdown.
   p=start(ls,afd);ls.b.close();finish(p,sig=0);ls.s.close()
  else:ls.close()
  os.close(afd);os.close(bfd);os.close(cfd)
  print('PASS',checks-n,'peer, key, FD, signal and deployment checks')
 print('TOTAL',checks,'assertions')
