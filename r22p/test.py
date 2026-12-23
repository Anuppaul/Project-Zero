"""Real native anchor/cache lifecycle and consumer tests; no hardware claims."""
import os,pathlib,subprocess as sp,tempfile,signal,time,struct,socket,random,sys,shutil
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22o'))
from vectors import ticket,RELEASES,signer
T=[ticket(1,0xffffffff,0)]+[ticket(i,i%2,1-i%2) for i in range(2,10)]
N=6567
assert all(len(x)==N for x in T)
checks=0
def check(ok,why):
 global checks
 assert ok,why
 checks+=1
def put(p,b,mode=0o600):p.write_bytes(b);p.chmod(mode)
def cmd(f,op,n,exe='lifecycle'):return [R/exe,*map(str,f),op,n]
def run(f,op,n,code=0,exe='lifecycle'):
 p=sp.run(cmd(f,op,n,exe),pass_fds=tuple(set(f)),capture_output=True,timeout=4)
 check((p.returncode,p.stdout,p.stderr)==(code,b'',b''),(op,n,p.returncode,code,p.stderr))
def stop(p):
 deadline=time.monotonic()+4
 while time.monotonic()<deadline:
  pid,s=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
  if pid:
   check(os.WIFSTOPPED(s) and os.WSTOPSIG(s)==signal.SIGSTOP,('stop',s));return
  time.sleep(.002)
 p.kill();p.wait();raise AssertionError('checkpoint timeout')
def pause(f,op,n,exe):
 p=sp.Popen(cmd(f,op,n,exe),pass_fds=f);stop(p);return p
def resume(p,code=0):
 os.kill(p.pid,signal.SIGCONT);check(p.wait(timeout=4)==code,'resume')
def kill(p):
 p.kill();check(p.wait(timeout=4)==-signal.SIGKILL,'kill')
def fnv(b):
 h=14695981039346656037
 for x in b:h=((h^x)*1099511628211)&0xffffffffffffffff
 return h
def frame(b):return struct.pack('<Q',len(b))+b
def expected(b):return struct.pack('<QQ',len(b),fnv(b))+b
def exchange(f,b=b'abc',mode='a',code=0):
 p=sp.run([R/'exchange',*map(str,f),mode],input=frame(b),pass_fds=tuple(set(f)),capture_output=True,timeout=4)
 check((p.returncode,p.stdout,p.stderr)==(code,expected(b) if code==0 else b'',b''),('exchange',p.returncode,code))
def ping(f,minor,code=0):
 a,b=socket.socketpair()
 p=sp.Popen([R/'ping',*map(str,f),str(a.fileno())],pass_fds=tuple(set((*f,a.fileno()))),stdout=sp.PIPE,stderr=sp.PIPE)
 a.close()
 with b:
  b.settimeout(4);wire=b''
  while x:=b.recv(1024):wire+=x
  body=b'PZ-PING-1'
  if code==0:
   check(wire==b'PZE1\x01\x01\x00\x00'+frame(body),'ping wire')
   b.sendall(b'PZE1\x01\x02\x00\x00'+struct.pack('<QQ',len(body),fnv(body)));b.shutdown(socket.SHUT_WR)
  else:check(wire==b'','no rejected wire')
  out,err=p.communicate(timeout=4)
  check((p.returncode,out,err)==(code,struct.pack('<IQ',minor,fnv(body)) if code==0 else b'',b''),('ping',p.returncode,out,err))
def fixture(t):
 a=t/'anchor';d=t/'cache';a.mkdir(mode=0o700);d.mkdir(mode=0o700)
 for i,b in enumerate(T,1):put(d/str(i),b)
 return a,d,(os.open(a,os.O_DIRECTORY),os.open(d,os.O_DIRECTORY))
def state(a,d,ai,di):
 for p,i in ((a/'active.pkg',ai),(d/'active.pkg',di)):
  check(not p.exists() if i==0 else p.read_bytes()==T[i-1],('state',str(p.name),i))
def close(f):
 for x in f:os.close(x)
def advance(f,i):run(f,'i' if i==1 else 'u' if i%2==0 else 'r',str(i))
# Nine epochs and every possible stale/future/wrong-operation candidate.
with tempfile.TemporaryDirectory() as tmp:
 a,d,f=fixture(pathlib.Path(tmp))
 run(f,'c','-',3)
 for i in range(1,10):
  op='i' if i==1 else 'u' if i%2==0 else 'r'
  for j in range(1,10):
   for k in 'iur':
    if (i,op)==(j,k):continue
    run(f,k,str(j),3);state(a,d,i-1,i-1)
  advance(f,i);state(a,d,i,i);exchange(f);ping(f,1-i%2)
  run(f,'c','-');state(a,d,i,i)
  run(f,op,str(i),3);state(a,d,i,i)
 # Restore entire cache directory from old snapshot (not merely one file).
 old=pathlib.Path(tmp)/'restored';old.mkdir(mode=0o700)
 for i,b in enumerate(T[:2],1):put(old/str(i),b)
 put(old/'active.pkg',T[0]);oldfd=os.open(old,os.O_DIRECTORY);g=(f[0],oldfd)
 exchange(g,code=3);ping(g,0,3);run(g,'u','2',3);run(g,'i','1',3)
 state(a,old,9,1);run(g,'c','-');state(a,old,9,9);exchange(g);ping(g,0)
 os.close(oldfd);close(f)
print('PASS',checks,'history, restored-directory and consumer assertions')
# Cache and authoritative anchor validation with malformed, old and future records.
base=checks;mutations=0
with tempfile.TemporaryDirectory() as tmp:
 a,d,f=fixture(pathlib.Path(tmp));advance(f,1);advance(f,2)
 active=d/'active.pkg';anchor=a/'active.pkg';e=T[1]
 for bad in (T[0],T[2],T[3],b'',e[:-1],e+b'x',RELEASES[1],ticket(2,0,1,signing_key=signer(1))):
  put(active,bad);exchange(f,code=3);ping(f,0,3);run(f,'c','-');state(a,d,2,2)
 for i in range(232*8):
  j=i//8;b=e[:j]+bytes([e[j]^(1<<(i%8))])+e[j+1:]
  put(active,b);exchange(f,code=3);ping(f,0,3);check(anchor.read_bytes()==e,'anchor unchanged');mutations+=1
 for j in range(232,N,17):
  b=e[:j]+bytes([e[j]^1])+e[j+1:]
  put(active,b);exchange(f,code=3);ping(f,0,3);check(anchor.read_bytes()==e,'anchor unchanged');mutations+=1
 run(f,'c','-');state(a,d,2,2)
 for bad in (e[:-1],e[:24]+bytes(64)+e[88:],RELEASES[1]):
  put(anchor,bad);exchange(f,code=3);ping(f,0,3);run(f,'c','-',3);run(f,'r','3',3);check(anchor.read_bytes()==bad,'invalid anchor never overwritten')
 put(anchor,e);state(a,d,2,2)
 # Same inode and wrong root permissions rejected even through distinct FDs.
 alias=os.open(a,os.O_DIRECTORY);run((f[0],alias),'c','-',3);exchange((f[0],alias),code=3);ping((f[0],alias),0,3);os.close(alias)
 d.chmod(0o755);run(f,'c','-',3);exchange(f,code=3);ping(f,0,3);d.chmod(0o700)
 # Corrupt/missing cache is recoverable; anchor content cannot be reset by that operation.
 active.unlink();exchange(f,code=3);ping(f,0,3);run(f,'c','-');state(a,d,2,2)
 # Explicitly demonstrate excluded joint restoration.
 put(anchor,T[0]);put(active,T[0]);run(f,'u','2');state(a,d,2,2)
 print('OBSERVED LIMITATION: restoring both trusted anchor and cache re-enables replay.')
 close(f)
print('PASS',checks-base,'cache/anchor rejection and recovery assertions;',mutations,'bit-mutated caches rejected by both consumers')
# All 15 process kill boundaries: three operations times five phases.
base=checks
for seq,op in ((1,'i'),(2,'u'),(3,'r')):
 for ph,exe in enumerate(('lifecycle-before','lifecycle-after','lifecycle-anchor-synced','lifecycle-cache-before','lifecycle-cache-after')):
  with tempfile.TemporaryDirectory() as tmp:
   a,d,f=fixture(pathlib.Path(tmp))
   for i in range(1,seq):advance(f,i)
   p=pause(f,op,str(seq),exe);ai=seq-1 if ph==0 else seq;di=seq if ph==4 else seq-1
   state(a,d,ai,di);run(f,'c','-',2)
   if ai!=di or ai==0:exchange(f,code=3);ping(f,0,3)
   else:exchange(f);ping(f,1-ai%2)
   kill(p);state(a,d,ai,di)
   if ph==0:advance(f,seq)
   else:
    run(f,op,str(seq),3);run(f,'c','-')
   state(a,d,seq,seq);exchange(f);ping(f,1-seq%2);run(f,'c','-');state(a,d,seq,seq)
   close(f)
print('PASS',checks-base,'15 interruption-boundary assertions')
# Cache publication failure after anchor commit, stage substitution, old reader.
base=checks
with tempfile.TemporaryDirectory() as tmp:
 a,d,f=fixture(pathlib.Path(tmp));advance(f,1)
 (d/'stage.pkg').mkdir()
 run(f,'u','2',4);state(a,d,2,1);run(f,'u','2',3);exchange(f,code=3)
 (d/'stage.pkg').rmdir();run(f,'c','-');state(a,d,2,2)
 p=pause(f,'r','3','lifecycle-cache-before');put(d/'stage.pkg',T[0]);resume(p,4);state(a,d,3,2);run(f,'c','-');state(a,d,3,3)
 # Before anchor rename, substitution of wrong authentic future ticket rejected.
 p=pause(f,'u','4','lifecycle-before');put(a/'stage.pkg',T[5]);resume(p,2);state(a,d,3,3)
 # Candidate replacement after anchor stage: signed private candidate remains authoritative.
 p=pause(f,'u','4','lifecycle-before');put(d/'4',T[5]);resume(p);state(a,d,4,4)
 p=sp.Popen([R/'exchange-snapshot',*map(str,f),'a'],pass_fds=f,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE);stop(p)
 advance(f,5);state(a,d,5,5);os.kill(p.pid,signal.SIGCONT);out,err=p.communicate(frame(b'abc'),timeout=4)
 check((p.returncode,out,err)==(0,expected(b'abc'),b''),'reader snapshot')
 # Actual transfer size and mode suite.
 rng=random.Random(2215)
 for n in (0,1,7,4095,4096,4097,65536,1048575,1048576):
  b=rng.randbytes(n)
  for mode in 'abf':exchange(f,b,mode)
 ping(f,0);close(f)
print('PASS',checks-base,'publication-failure/reader/transfer assertions;',checks,'FINAL assertions')
