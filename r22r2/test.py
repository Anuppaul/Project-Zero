"""Independent wire/receipt oracle; actual native manager, worker and consumers."""
import pathlib,sys,os,socket,subprocess as sp,tempfile,struct,time,signal,threading
R=pathlib.Path(__file__).resolve().parent;Q=R.parent/'r22q';C=R.parent/'r22r'
sys.path.insert(0,str(Q));import vectors as v
T=[v.transition(1,0xffffffff,0)]+[v.transition(i,i%2,1-i%2) for i in range(2,7)]
A=[[v.advance(d,r) for r in T] for d in (0,1)]
checks=0
def ck(c,msg):
 global checks
 assert c,msg
 checks+=1
def fnv(b):
 h=14695981039346656037
 for x in b:h=((h^x)*1099511628211)&0xffffffffffffffff
 return h
def frame(b):return struct.pack('<Q',len(b))+b
def expected(b):return struct.pack('<QQ',len(b),fnv(b))+b
def recv(s):
 s.settimeout(7);out=b''
 while (x:=s.recv(65536)):out+=x
 return out
def put(p,b):p.write_bytes(b);p.chmod(0o600)
def authority(fd,dep=0):
 a,b=socket.socketpair()
 p=sp.Popen([Q/'authority',str(a.fileno()),str(fd),'ab'[dep]],pass_fds=(a.fileno(),fd),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
 a.close();p.stdin.write(v.SERVER_SK);p.stdin.close();return p,b
def advance(afd,cfd,dep,i,op='a'):
 p,b=authority(afd,dep)
 with b:
  q=sp.run([C/'cache',str(b.fileno()),str(cfd),'ab'[dep],op],pass_fds=(b.fileno(),cfd),input=A[dep][i] if op=='a' else b'',capture_output=True,timeout=7)
 ck((q.returncode,q.stdout,q.stderr)==(0,T[i],b''),('cache',q.returncode,len(q.stdout)))
 ck(p.wait(timeout=7)==0,'authority')
def launch(sock,cfd,dep,app,b=b'abc',mode='a',variant='R2',anchor=None):
 data=None;fds=[];argv=[R/app,str(sock.fileno()),str(cfd),'ab'[dep]] if variant=='R2' else [R.parent/'r22p'/app,str(anchor),str(cfd)]
 fds=[sock.fileno(),cfd] if variant=='R2' else [anchor,cfd]
 if app=='ping':
  a,data=socket.socketpair();argv.append(str(a.fileno()));fds.append(a.fileno())
 else:argv.append(mode)
 p=sp.Popen(argv,pass_fds=tuple(fds),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
 if sock is not None:sock.close()
 if app=='ping':a.close();p.stdin.close();p.stdin=None
 return p,data
def finish(p,data,app,b=b'abc',minor=0,code=0):
 if app=='ping':
  with data:
   data.settimeout(7);wire=b''
   if code==0:
    body=b'PZ-PING-1'
    # Native client half closes after frame.
    wire=recv(data);ck(wire==b'PZE1\x01\x01\x00\x00'+frame(body),('ping wire',wire))
    data.sendall(b'PZE1\x01\x02\x00\x00'+struct.pack('<QQ',len(body),fnv(body)));data.shutdown(socket.SHUT_WR)
   else:ck(recv(data)==b'','rejected ping must not send')
  out,err=p.communicate(timeout=7)
  want=struct.pack('<IQ',minor,fnv(b'PZ-PING-1')) if code==0 else b''
 else:
  out,err=p.communicate(frame(b),timeout=7);want=expected(b) if code==0 else b''
 ck((p.returncode,out,err)==(code,want,b''),(app,p.returncode,code,len(out),len(want),err))
def real(afd,cfd,dep,app,b=b'abc',mode='a',minor=0,code=0):
 p,s=authority(afd,dep);q,d=launch(s,cfd,dep,app,b,mode)
 finish(q,d,app,b,minor,code);ck(p.wait(timeout=7)==0,('authority',p.returncode))
def fake(cfd,dep,app,builder,code=3,minor=0):
 a,s=socket.socketpair();q,d=launch(a,cfd,dep,app)
 with s:
  req=recv(s);ck(len(req)==v.WIRE and req==v.query(dep,req[-32:]),'query exact')
  try:s.sendall(builder(req));s.shutdown(socket.SHUT_WR)
  except (BrokenPipeError,ConnectionResetError):pass
 finish(q,d,app,minor=minor,code=code);return req
def root(t,name):
 p=t/name;p.mkdir(mode=0o700);return p,os.open(p,os.O_DIRECTORY)
def stopped(p):
 limit=time.monotonic()+4
 while time.monotonic()<limit:
  pid,s=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
  if pid:ck(os.WIFSTOPPED(s) and os.WSTOPSIG(s)==signal.SIGSTOP,'snapshot stop');return
  time.sleep(.002)
 p.kill();p.wait();raise AssertionError('stop timeout')
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp);ad,afd=root(t,'authority-a');bd,bfd=root(t,'authority-b');cd,cfd=root(t,'cache');cache=cd/'cache.pkg'
  for i in range(len(T)):
   advance(afd,cfd,0,i)
   for mode in 'abf':
    for body in (b'',b'abc',bytes(range(256))*17):
     real(afd,cfd,0,'exchange',body,mode)
   real(afd,cfd,0,'ping',minor=(0 if i==0 else i%2))
  advance(bfd,cfd,1,0);real(bfd,cfd,1,'ping',minor=0);real(bfd,cfd,1,'exchange')
  # Different deployment with different authorized state.
  for app in ('exchange','ping'):real(afd,cfd,0,app,code=3)
  advance(afd,cfd,0,5,'q')
  for app in ('exchange','ping'):real(afd,cfd,0,app,minor=1)
  # Maximum supported exchange payload and operation input boundaries.
  real(afd,cfd,0,'exchange',bytes(range(256))*4096,'f')
  for malformed in (b'',struct.pack('<Q',1048577),frame(b'abc')+b'x',struct.pack('<Q',4)+b'abc'):
   p,s=authority(afd);q,d=launch(s,cfd,0,'exchange')
   out,err=q.communicate(malformed,timeout=7)
   ck((q.returncode,out,err)==(1,b'',b''),'malformed app input');ck(p.wait(timeout=7)==0,'authority')
  n=checks;print('PASS',n,'real progression, modes and independent app output')
  old,ofd=root(t,'restored');put(old/'cache.pkg',T[0])
  for app in ('exchange','ping'):real(afd,ofd,0,app,code=3)
  os.close(ofd)
  for bad in (T[0],T[2],b'',T[-1][:-1],T[-1]+b'x'):
   put(cache,bad)
   for app in ('exchange','ping'):real(afd,cfd,0,app,code=3)
   ck(cache.read_bytes()==bad,'cache unchanged')
  cache.unlink()
  for app in ('exchange','ping'):real(afd,cfd,0,app,code=3)
  advance(afd,cfd,0,5,'q')
  # All header/signature bits, sampled body bytes tested as persisted cache.
  mut=0
  for off in (*range(232),*range(232,v.REC,97)):
   for bit in (range(8) if off<232 else (0,)):
    bad=T[-1][:off]+bytes([T[-1][off]^(1<<bit)])+T[-1][off+1:];put(cache,bad)
    for app in ('exchange','ping'):real(afd,cfd,0,app,code=3)
    ck(cache.read_bytes()==bad,'cache unchanged');mut+=1
  advance(afd,cfd,0,5,'q')
  print('PASS',checks-n,'cache rejection assertions;',mut,'mutations rejected by both')
  n=checks
  nonce=set()
  def good(r):
   ck(r[-32:] not in nonce,'fresh sampled nonce');nonce.add(r[-32:]);return v.response(0,r[-32:],0,T[-1])
  first=fake(cfd,0,'exchange',good,0)
  replay=v.response(0,first[-32:],0,T[-1])
  builders=(lambda r:replay,lambda r:v.response(1,r[-32:],0,T[-1]),lambda r:v.response(0,r[-32:],0,T[-1],v.AUTH),lambda r:v.response(0,bytes(32),0,T[-1]),lambda r:v.response(0,r[-32:],0,T[0]),lambda r:v.response(0,r[-32:],1,T[-1]),lambda r:v.response(0,r[-32:],2,bytes(v.REC)),lambda r:v.response(0,r[-32:],3,T[-1]),lambda r:v.response(0,r[-32:],0,T[-1])[:-1],lambda r:v.response(0,r[-32:],0,T[-1])+b'x')
  for app in ('exchange','ping'):
   for build in builders:fake(cfd,0,app,build)
   fake(cfd,0,app,good,0,1)
  mut=0
  for off in (*range(64),*range(v.RESP_MSG,v.WIRE),*range(64,v.RESP_MSG,73)):
   for bit in (range(8) if off<64 or off>=v.RESP_MSG else (0,)):
    def flip(r,off=off,bit=bit):
     b=v.response(0,r[-32:],0,T[-1]);return b[:off]+bytes([b[off]^(1<<bit)])+b[off+1:]
    for app in ('exchange','ping'):fake(cfd,0,app,flip)
    mut+=1
  print('PASS',checks-n,'wire rejection assertions;',mut,'mutations rejected by both')
  n=checks
  # Actual empty authority and cache path policy must fail closed.
  ed,efd=root(t,'empty-authority')
  for app in ('exchange','ping'):real(efd,cfd,0,app,code=3)
  os.close(efd)
  cd.chmod(0o755)
  for app in ('exchange','ping'):real(afd,cfd,0,app,code=3)
  cd.chmod(0o700)
  outside=t/'outside';put(outside,T[-1]);cache.unlink();cache.symlink_to(outside)
  for app in ('exchange','ping'):real(afd,cfd,0,app,code=3)
  ck(outside.read_bytes()==T[-1],'external target unchanged');cache.unlink();advance(afd,cfd,0,5,'q')
  # No authority returns bytes; silent peer bounded independently for both apps.
  for app in ('exchange','ping'):
   a,b=socket.socketpair();p,d=launch(a,cfd,0,app);recv(b);b.close();finish(p,d,app,code=3)
   a,b=socket.socketpair();start=time.monotonic();p,d=launch(a,cfd,0,app);recv(b);finish(p,d,app,code=-signal.SIGALRM);b.close()
   ck(4.5<=time.monotonic()-start<=6.5,'startup deadline')
  # Same socket or dup alias rejected before wire output.
  for alias in (False,True):
   a,b=socket.socketpair();other=os.dup(a.fileno()) if alias else a.fileno()
   p=sp.Popen([R/'ping',str(a.fileno()),str(cfd),'a',str(other)],pass_fds=tuple({a.fileno(),other,cfd}),stdout=sp.PIPE,stderr=sp.PIPE)
   a.close()
   if alias:os.close(other)
   with b:ck(recv(b)==b'','alias no traffic')
   ck((p.wait(timeout=7),p.stdout.read(),p.stderr.read())==(3,b'',b''),'alias denied')
  # Snapshot activated, path replaced while stopped. Execution uses authenticated snapshot.
  p,s=authority(afd);q,d=launch(s,cfd,0,'exchange-snapshot');stopped(q);put(cache,T[0]);q.send_signal(signal.SIGCONT)
  finish(q,d,'exchange-snapshot');ck(p.wait(timeout=7)==0,'snapshot authority')
  for app in ('exchange','ping'):real(afd,cfd,0,app,code=3)
  advance(afd,cfd,0,5,'q')
  for app in ('exchange','ping'):real(afd,cfd,0,app,minor=1)
  print('PASS',checks-n,'unavailability, deadline, socket alias, snapshot, recovery')
  for fd in (afd,bfd,cfd):os.close(fd)
 print('TOTAL',checks,'assertions')
