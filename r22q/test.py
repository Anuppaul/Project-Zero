"""Native socketpair acceptance; Python independent wire/signature oracle only."""
import pathlib,os,subprocess as sp,socket,tempfile,signal,time,struct,hashlib,random
import vectors as v
R=pathlib.Path(__file__).resolve().parent
T=[v.transition(1,0xffffffff,0)]+[v.transition(i,i%2,1-i%2) for i in range(2,10)]
A=[[v.advance(d,x) for x in T] for d in (0,1)]
checks=0
def check(ok,why):
 global checks
 assert ok,why
 checks+=1
def readall(s):
 s.settimeout(6);out=b''
 while True:
  b=s.recv(32768)
  if not b:return out
  out+=b
  if len(out)>v.WIRE:raise AssertionError('oversize response')
def start(fd,dep=0,exe='authority',secret=v.SERVER_SK,preexec=None):
 a,b=socket.socketpair()
 p=sp.Popen([R/exe,str(a.fileno()),str(fd),'ab'[dep]],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(a.fileno(),fd),preexec_fn=preexec);a.close()
 p.stdin.write(secret);p.stdin.close()
 return p,b
def run(fd,dep,op,ticket=b'',code=0,record=b'',exe='authority'):
 p,b=start(fd,dep,exe)
 with b:
  q=sp.run([R/'client',str(b.fileno()),'ab'[dep],op],input=ticket,pass_fds=(b.fileno(),),capture_output=True,timeout=7)
 check((q.returncode,q.stdout,q.stderr)==(code,record,b''),(dep,op,q.returncode,code,len(q.stdout)))
 check(p.wait(timeout=7)==0,('authority',p.returncode,p.stderr.read()))
def wire(fd,request,dep=0,valid=True):
 p,b=start(fd,dep)
 with b:
  try:b.sendall(request);b.shutdown(socket.SHUT_WR);out=readall(b)
  except (BrokenPipeError,ConnectionResetError):out=b''
 rc=p.wait(timeout=7)
 if valid:
  check(rc==0 and len(out)==v.WIRE,('wire valid',rc,len(out)))
  v.SERVER.public_key().verify(out[v.RESP_MSG:],out[:v.RESP_MSG])
  check(out[:8]==b'PZANCR01' and out[8:24]==v.DEP[dep] and out[24:56]==request[-32:],'oracle context')
 else:check(rc!=0 and out==b'',('wire rejection',rc,len(out)))
 return out
def fake(dep,op,ticket,builder,code=4,record=b''):
 a,b=socket.socketpair()
 p=sp.Popen([R/'client',str(a.fileno()),'ab'[dep],op],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(a.fileno(),));a.close()
 p.stdin.write(ticket);p.stdin.close()
 with b:
  req=readall(b)
  check(len(req)==v.WIRE and req[:8]==b'PZANCQ01' and req[8:24]==v.DEP[dep],'native request context')
  payload=builder(req)
  try:b.sendall(payload);b.shutdown(socket.SHUT_WR)
  except (BrokenPipeError,ConnectionResetError):pass
 rc=p.wait(timeout=7);out=p.stdout.read();err=p.stderr.read()
 check((rc,out,err)==(code,record,b''),('fake response',rc,code,len(out)))
 return req
def state(d,dep,i):
 f=d/'active.pkg'
 check(not f.exists() if i==0 else f.read_bytes()==A[dep][i-1],('state',dep,i))
def stop(p):
 deadline=time.monotonic()+4
 while time.monotonic()<deadline:
  pid,s=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
  if pid:
   check(os.WIFSTOPPED(s) and os.WSTOPSIG(s)==signal.SIGSTOP,('stop',s));return
  time.sleep(.002)
 p.kill();p.wait();raise AssertionError('stop timeout')
# Native end-to-end progression and all stale/skipped authorized transitions.
with tempfile.TemporaryDirectory() as t:
 d=pathlib.Path(t);fd=os.open(d,os.O_DIRECTORY)
 run(fd,0,'q',code=2);state(d,0,0)
 for i in range(1,10):
  for j in range(1,10):
   if i==j:continue
   run(fd,0,'a',A[0][j-1],2 if i==1 else 3,b'' if i==1 else T[i-2]);state(d,0,i-1)
  run(fd,0,'a',A[0][i-1],record=T[i-1]);state(d,0,i)
  run(fd,0,'q',record=T[i-1]);run(fd,0,'a',A[0][i-1],3,T[i-1]);state(d,0,i)
 os.close(fd)
print('PASS',checks,'native progression/query/replay assertions')
base=checks;rejected=0
with tempfile.TemporaryDirectory() as t:
 a=pathlib.Path(t)/'a';b=pathlib.Path(t)/'b';a.mkdir(mode=0o700);b.mkdir(mode=0o700)
 fa=os.open(a,os.O_DIRECTORY);fb=os.open(b,os.O_DIRECTORY)
 run(fa,0,'a',A[0][0],record=T[0]);run(fb,1,'a',A[1][0],record=T[0])
 nonce=bytes(range(32))
 for bad in (A[1][1]+nonce,A[0][1][:-1]+nonce,A[0][1]+nonce+b'x',b'',v.query(1,nonce),v.query(0,nonce)[:32]+b'x'+v.query(0,nonce)[33:],
             v.advance(0,T[1],v.SERVER)+nonce):
  wire(fa,bad,valid=False);state(a,0,1);rejected+=1
 # mutate every bit of request header and authorization signature, sample transition bytes.
 good=A[0][1]+nonce
 for offset in (*range(32),*range(v.SIGNED,v.TICKET)):
  for bit in range(8):
   bad=good[:offset]+bytes([good[offset]^(1<<bit)])+good[offset+1:]
   wire(fa,bad,valid=False);state(a,0,1);rejected+=1
 for offset in range(32,v.SIGNED,73):
  bad=good[:offset]+bytes([good[offset]^1])+good[offset+1:]
  wire(fa,bad,valid=False);state(a,0,1);rejected+=1
 # A valid signed ticket cannot be accepted by another deployment.
 wire(fb,A[0][1]+nonce,1,False);state(b,1,1)
 # Current state itself is deployment-bound; copy A authority state into B.
 (b/'active.pkg').write_bytes(A[0][0])
 wire(fb,v.query(1,nonce),1,False)
 check((b/'active.pkg').read_bytes()==A[0][0],'foreign state retained')
 # Restore B legitimate state and advance independently.
 (b/'active.pkg').write_bytes(A[1][0]);run(fb,1,'a',A[1][1],record=T[1]);state(b,1,2)
 # End-to-end signed reply agrees with independent external signature oracle.
 out=wire(fa,good);check(out==v.response(0,nonce,0,T[1]),'oracle exact advance');state(a,0,2)
 out=wire(fa,good);check(out==v.response(0,nonce,1,T[1]),'oracle exact conflict');state(a,0,2)
 os.close(fa);os.close(fb)
print('PASS',checks-base,'authority framing/deployment/mutation assertions;',rejected,'malformed requests rejected')
base=checks
# Fake authority: validate nonce freshness, signatures, binding, wrong operation result.
seen=set()
def good(req):
 nonce=req[-32:];check(nonce not in seen,'unique nonce sample');seen.add(nonce)
 return v.response(0,nonce,0,T[0])
first=fake(0,'q',b'',good,0,T[0]);old_reply=v.response(0,first[-32:],0,T[0])
fake(0,'q',b'',lambda req:old_reply) # actual replay from previous nonce
cases=[
 lambda r:v.response(1,r[-32:],0,T[0]),
 lambda r:v.response(0,r[-32:],0,T[0],v.AUTH),
 lambda r:v.response(0,bytes(32),0,T[0]),
 lambda r:v.response(0,r[-32:],0,T[0][:-1]+b'x'),
 lambda r:v.response(0,r[-32:],3,T[0]),
 lambda r:v.response(0,r[-32:],2,T[0]),
 lambda r:v.response(0,r[-32:],1,T[0]),
 lambda r:v.response(0,r[-32:],0,T[0])[:-1],
 lambda r:v.response(0,r[-32:],0,T[0])+b'x',
]
for b in cases:fake(0,'q',b'',b)
# Valid signed success for another record cannot acknowledge the submitted advance.
fake(0,'a',A[0][1],lambda r:v.response(0,r[-32:],0,T[0]))
fake(0,'a',A[0][1],lambda r:v.response(0,r[-32:],1,T[0]),3,T[0])
# Signed header+signature bit mutations and sampled payload via independent signer.
mut=0
for off in (*range(64),*range(v.RESP_MSG,v.WIRE)):
 for bit in range(8):
  def mutate(r,off=off,bit=bit):
   b=v.response(0,r[-32:],0,T[0]);return b[:off]+bytes([b[off]^(1<<bit)])+b[off+1:]
  fake(0,'q',b'',mutate);mut+=1
for off in range(64,v.RESP_MSG,73):
 def mutate(r,off=off):
  b=v.response(0,r[-32:],0,T[0]);return b[:off]+bytes([b[off]^1])+b[off+1:]
 fake(0,'q',b'',mutate);mut+=1
print('PASS',checks-base,'client response authentication assertions;',mut,'bit-mutated responses rejected')
# Real process interruption before/after commit and reconnect query.
base=checks
for exe in ('authority-before','authority-after'):
 with tempfile.TemporaryDirectory() as t:
  d=pathlib.Path(t);fd=os.open(d,os.O_DIRECTORY);run(fd,0,'a',A[0][0],record=T[0])
  p,b=start(fd,0,exe)
  with b:
   b.sendall(A[0][1]+bytes(range(32)));b.shutdown(socket.SHUT_WR);stop(p)
   state(d,0,1 if exe.endswith('before') else 2)
   # A concurrent request cannot obtain lock while the authority is stopped.
   wire(fd,v.query(0,bytes(32)),valid=False)
   p.kill();check(p.wait(timeout=7)==-signal.SIGKILL,'killed')
  # Fresh authenticated query establishes which commit happened.
  i=1 if exe.endswith('before') else 2
  run(fd,0,'q',record=T[i-1])
  if i==1:run(fd,0,'a',A[0][1],record=T[1])
  else:run(fd,0,'a',A[0][1],3,T[1])
  state(d,0,2);os.close(fd)
# Disconnect without reading ACK after durable-intended commit; new query wins.
with tempfile.TemporaryDirectory() as t:
 d=pathlib.Path(t);fd=os.open(d,os.O_DIRECTORY)
 p,b=start(fd,0,'authority-after')
 b.sendall(A[0][0]+bytes(range(32)));b.shutdown(socket.SHUT_WR);stop(p);state(d,0,1);b.close()
 os.kill(p.pid,signal.SIGCONT);p.wait(timeout=7)
 run(fd,0,'q',record=T[0]);state(d,0,1);run(fd,0,'a',A[0][0],3,T[0]);os.close(fd)
print('PASS',checks-base,'interruption/disconnect/uncertain acknowledgement assertions;',checks,'FINAL assertions')
base=checks
# Sample 32 additional independent kernel nonces, all signed responses accepted.
for i in range(32):fake(0,'q',b'',good,0,T[0])
# Wrong configured key and malformed/truncated input cannot produce a signed response.
with tempfile.TemporaryDirectory() as t:
 d=pathlib.Path(t);fd=os.open(d,os.O_DIRECTORY)
 for secret in (v.SERVER_SK[:-1],v.SERVER_SK+b'x',bytes(64)):
  p,b=start(fd,0,secret=secret)
  with b:
   try:b.sendall(v.query(0,bytes(32)));b.shutdown(socket.SHUT_WR);out=readall(b)
   except (BrokenPipeError,ConnectionResetError):out=b''
  check(p.wait(timeout=7)==4 and out==b'','secret rejects');state(d,0,0)
 # Deadline measured concurrently for client awaiting response and authority awaiting exact EOF.
 def inhibit_alarm():
  signal.signal(signal.SIGALRM,signal.SIG_IGN);signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM})
 p,b=start(fd,preexec=inhibit_alarm);b.sendall(A[0][0]+bytes(32))  # intentionally withhold half-close
 a,c=socket.socketpair()
 q=sp.Popen([R/'client',str(a.fileno()),'a','q'],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(a.fileno(),),preexec_fn=inhibit_alarm);a.close()
 start_time=time.monotonic();req=readall(c);check(len(req)==v.WIRE,'stalled client request complete')
 check(q.wait(timeout=7)==-signal.SIGALRM and q.stdout.read()==b'','client absolute deadline')
 check(p.wait(timeout=7)==-signal.SIGALRM,'authority absolute deadline');elapsed=time.monotonic()-start_time
 check(3.0<elapsed<7.0,('deadline elapsed',elapsed));state(d,0,0);b.close();c.close();os.close(fd)
 print('DEADLINE both stalled processes terminated, elapsed seconds',round(elapsed,3))
print('PASS',checks-base,'nonce/key/deadline assertions;',checks,'FINAL total assertions')
