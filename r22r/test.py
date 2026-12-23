"""Independent Python wire oracle and process tests; no project executable instructions generated."""
import pathlib,sys,os,socket,subprocess as sp,tempfile,signal,time
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22q'))
import vectors as v
T=[v.transition(1,0xffffffff,0)]+[v.transition(i,i%2,1-i%2) for i in range(2,7)]
A=[[v.advance(d,r) for r in T] for d in (0,1)]
checks=0
def ck(c,msg):
 global checks
 assert c,msg
 checks+=1
def start_authority(fd,dep=0,exe='authority'):
 a,b=socket.socketpair()
 p=sp.Popen([R.parent/'r22q'/exe,str(a.fileno()),str(fd),'ab'[dep]],pass_fds=(a.fileno(),fd),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
 a.close();p.stdin.write(v.SERVER_SK);p.stdin.close()
 return p,b
def launch(b,cfd,dep=0,op='q',ticket=b'',exe='cache'):
 p=sp.Popen([R/exe,str(b.fileno()),str(cfd),'ab'[dep],op],pass_fds=(b.fileno(),cfd),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE);b.close()
 p.stdin.write(ticket);p.stdin.close()
 return p
def result(p,code,record=b''):
 rc=p.wait(timeout=7);out=p.stdout.read();err=p.stderr.read()
 ck((rc,out,err)==(code,record,b''),(rc,code,len(out),len(record),err))
def transaction(afd,cfd,dep=0,op='q',ticket=b'',code=0,record=b'',exe='cache'):
 p,b=start_authority(afd,dep)
 q=launch(b,cfd,dep,op,ticket,exe)
 result(q,code,record)
 ck(p.wait(timeout=7)==0,('authority',p.returncode,p.stderr.read()))
def state(d,record):
 f=d/'cache.pkg'
 ck(not f.exists() if record is None else f.read_bytes()==record,('cache',record is None))
 if record is not None:ck((f.stat().st_mode&0o777)==0o600,'cache mode')
def recv(s):
 s.settimeout(7);out=b''
 while True:
  x=s.recv(8192)
  if not x:return out
  out+=x
def fake(cfd,build,dep=0,op='q',ticket=b'',code=4,record=b''):
 a,b=socket.socketpair();p=launch(a,cfd,dep,op,ticket)
 with b:
  req=recv(b)
  ck(len(req)==v.WIRE and req[:8]==b'PZANCQ01' and req[8:24]==v.DEP[dep],'request')
  try:b.sendall(build(req));b.shutdown(socket.SHUT_WR)
  except (BrokenPipeError,ConnectionResetError):pass
 result(p,code,record)
 return req
def stopped(p):
 until=time.monotonic()+4
 while time.monotonic()<until:
  pid,s=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
  if pid:
   ck(os.WIFSTOPPED(s) and os.WSTOPSIG(s)==signal.SIGSTOP,('stop',s));return
  time.sleep(.002)
 p.kill();p.wait();raise AssertionError('stop timeout')
def root(base,name):
 d=base/name;d.mkdir(mode=0o700);return d,os.open(d,os.O_DIRECTORY)
with tempfile.TemporaryDirectory() as tmp:
 base=pathlib.Path(tmp);ad,afd=root(base,'authority');cd,cfd=root(base,'cache')
 transaction(afd,cfd,code=2);state(cd,None)
 for i in range(len(T)):
  transaction(afd,cfd,op='a',ticket=A[0][i],record=T[i]);state(cd,T[i])
  ck((ad/'active.pkg').read_bytes()==A[0][i],'authority exact')
  transaction(afd,cfd,op='a',ticket=A[0][i],code=3,record=T[i]);state(cd,T[i])
  transaction(afd,cfd,record=T[i]);state(cd,T[i])
 for restored in (T[0],b'corrupt',b'',T[-1][:-1]):
  (cd/'cache.pkg').write_bytes(restored);transaction(afd,cfd,record=T[-1]);state(cd,T[-1])
 (cd/'cache.pkg').unlink();transaction(afd,cfd,record=T[-1]);state(cd,T[-1])
 # Fresh signed empty or conflict cannot replace cache.
 bd,bfd=root(base,'authority-b')
 transaction(bfd,cfd,dep=1,code=2);state(cd,T[-1])
 transaction(bfd,cfd,dep=1,op='a',ticket=A[1][0],record=T[0]);state(cd,T[0])
 transaction(afd,cfd,record=T[-1]);state(cd,T[-1])
 os.close(bfd)
 print('PASS',checks,'progression, conflict, restoration and deployment checks')
 n=checks
 first=fake(cfd,lambda r:v.response(0,r[-32:],0,T[-1]),code=0,record=T[-1])
 replay=v.response(0,first[-32:],0,T[0])
 builders=[lambda r:replay,lambda r:v.response(1,r[-32:],0,T[0]),lambda r:v.response(0,r[-32:],0,T[0],v.AUTH),
 lambda r:v.response(0,bytes(32),0,T[0]),lambda r:v.response(0,r[-32:],0,T[0][:-1]+b'x'),
 lambda r:v.response(0,r[-32:],3,T[0]),lambda r:v.response(0,r[-32:],2,T[0]),
 lambda r:v.response(0,r[-32:],1,T[0]),lambda r:v.response(0,r[-32:],0,T[0])[:-1],lambda r:v.response(0,r[-32:],0,T[0])+b'x']
 for builder in builders:fake(cfd,builder);state(cd,T[-1])
 fake(cfd,lambda r:v.response(0,r[-32:],0,T[0]),op='a',ticket=A[0][1]);state(cd,T[-1])
 count=0
 for off in (*range(64),*range(v.RESP_MSG,v.WIRE),*range(64,v.RESP_MSG,73)):
  for bit in (range(8) if off<64 or off>=v.RESP_MSG else (0,)):
   def mutate(req,off=off,bit=bit):
    b=v.response(0,req[-32:],0,T[0]);return b[:off]+bytes([b[off]^(1<<bit)])+b[off+1:]
   fake(cfd,mutate);state(cd,T[-1]);count+=1
 print('PASS',checks-n,'response rejection assertions;',count,'wire mutations')
 n=checks
 # Rejected cache root, no authority, reserved stage symlink safely replaced.
 a,b=socket.socketpair();cd.chmod(0o755);p=launch(a,cfd);result(p,4);b.close();cd.chmod(0o700);state(cd,T[-1])
 a,b=socket.socketpair();p=launch(a,cfd);recv(b);b.close();result(p,4);state(cd,T[-1])
 outside=base/'outside';outside.write_bytes(b'keep');(cd/'cache.stage').symlink_to(outside)
 transaction(afd,cfd,record=T[-1]);ck(outside.read_bytes()==b'keep','symlink target');state(cd,T[-1])
 for probe in ('cache-before','cache-after'):
  (cd/'cache.pkg').write_bytes(T[0]);p,b=start_authority(afd);q=launch(b,cfd,exe=probe);stopped(q)
  state(cd,T[0] if probe.endswith('before') else T[-1])
  a,b=socket.socketpair();other=launch(a,cfd);result(other,4);b.close()
  q.kill();result(q,-signal.SIGKILL);ck(p.wait(timeout=7)==0,'authority completed')
  transaction(afd,cfd,record=T[-1]);state(cd,T[-1]);ck(not (cd/'cache.stage').exists(),'stage cleaned')
 # substitution between close and stage revalidation (valid but different record)
 (cd/'cache.pkg').write_bytes(T[0]);p,b=start_authority(afd);q=launch(b,cfd,exe='cache-before');stopped(q)
 (cd/'cache.stage').write_bytes(T[1]);q.send_signal(signal.SIGCONT);result(q,4);state(cd,T[0]);ck(p.wait(timeout=7)==0,'authority completed')
 transaction(afd,cfd,record=T[-1]);state(cd,T[-1])
 # Authority commits but dies before ACK: cache must remain old until a fresh query.
 ticket=v.advance(0,v.transition(7,1,0))
 p,b=start_authority(afd,exe='authority-after');q=launch(b,cfd,op='a',ticket=ticket);stopped(p)
 state(cd,T[-1]);p.kill();ck(p.wait(timeout=7)==-signal.SIGKILL,'lost ACK');result(q,4)
 state(cd,T[-1]);transaction(afd,cfd,record=ticket[32:32+6567]);state(cd,ticket[32:32+6567])
 # Silent connected peer: absolute deadline must expire without cache writes.
 a,b=socket.socketpair();start=time.monotonic();q=launch(a,cfd);recv(b);result(q,-signal.SIGALRM)
 ck(4.5<=time.monotonic()-start<=6.5,'absolute deadline');b.close();state(cd,ticket[32:32+6567])
 os.close(afd);os.close(cfd)
 print('PASS',checks-n,'root, availability, lock, stage substitution and kill/recovery checks')
print('TOTAL',checks,'assertions')
