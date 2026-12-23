"""Independent native lifecycle, signed transition and consumer regression."""
import os,pathlib,subprocess as sp,tempfile,signal,time,struct,socket,random
from vectors import ticket,RELEASES,signer,key
R=pathlib.Path(__file__).resolve().parent
P=R.parent
N=6567
T=[ticket(1,0xffffffff,0)]
T += [ticket(i,(i%2),1-(i%2)) for i in range(2,10)]
# T index i-1, target 0 for odd sequence, 1 for even.
assert all(struct.unpack_from('<QII',x,8)==(i,0xffffffff if i==1 else i%2,1-i%2) for i,x in enumerate(T,1))
assert all(len(x)==N for x in T)
checks=0
def check(ok,why):
 global checks
 assert ok,why
 checks+=1
def put(path,b,mode=0o600):path.write_bytes(b);path.chmod(mode)
def cmd(fd,op,n,exe='lifecycle'):return [R/exe,str(fd),op,n]
def run(fd,op,n,code=0,exe='lifecycle'):
 p=sp.run(cmd(fd,op,n,exe),pass_fds=(fd,),capture_output=True,timeout=4)
 check((p.returncode,p.stdout,p.stderr)==(code,b'',b''),(op,n,p.returncode,code,p.stderr))
def stop(p):
 deadline=time.monotonic()+4
 while time.monotonic()<deadline:
  pid,s=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
  if pid:
   check(os.WIFSTOPPED(s) and os.WSTOPSIG(s)==signal.SIGSTOP,('stop',s));return
  time.sleep(.002)
 p.kill();p.wait();raise AssertionError('checkpoint timeout')
def paused(fd,op,n,exe):
 p=sp.Popen(cmd(fd,op,n,exe),pass_fds=(fd,));stop(p);return p
def resume(p,code=0):
 os.kill(p.pid,signal.SIGCONT);check(p.wait(timeout=4)==code,'resume')
def kill(p):
 p.kill();check(p.wait(timeout=4)==-signal.SIGKILL,'interruption')
def fnv(b):
 h=14695981039346656037
 for x in b:h=((h^x)*1099511628211)&0xffffffffffffffff
 return h
def frame(b):return struct.pack('<Q',len(b))+b
def expected(b):return struct.pack('<QQ',len(b),fnv(b))+b
def exchange(fd,b=b'abc',mode='a',code=0):
 p=sp.run([R/'exchange',str(fd),mode],input=frame(b),pass_fds=(fd,),capture_output=True,timeout=4)
 check((p.returncode,p.stdout,p.stderr)==(code,expected(b) if code==0 else b'',b''),('exchange',p.returncode,code))
def ping(fd,minor,code=0):
 a,b=socket.socketpair()
 p=sp.Popen([R/'ping',str(fd),str(a.fileno())],pass_fds=(fd,a.fileno()),stdout=sp.PIPE,stderr=sp.PIPE)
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
  check((p.returncode,out,err)==(code,struct.pack('<IQ',minor,fnv(body)) if code==0 else b'',b''),('ping',p.returncode,out))
def fixture(d):
 for i,b in enumerate(T,1):put(d/str(i),b)
 return os.open(d,os.O_DIRECTORY)
def active(d,i):
 a=d/'active.pkg'
 check(not a.exists() if i==0 else a.read_bytes()==T[i-1],('active',i))
# Valid transition history, wrong operation, duplicate/skip/replay at every step.
with tempfile.TemporaryDirectory() as t:
 d=pathlib.Path(t);fd=fixture(d)
 for i in range(1,10):
  op='i' if i==1 else 'u' if i%2==0 else 'r'
  for j in range(1,10):
   for k in 'iur':
    if (i,op)==(j,k):continue
    run(fd,k,str(j),3);active(d,i-1)
  run(fd,op,str(i));active(d,i)
  check(not (d/'stage.pkg').exists(),'no stage after commit')
  run(fd,op,str(i),3);active(d,i)
  exchange(fd);ping(fd,1-i%2)
 # All releases can still be acted on when freshly signed at next sequence, not before.
 os.close(fd)
print('PASS',checks,'transition/history/consumer assertions')
# malformed signed candidate at seq2, plus active consumers
base=checks;rejected=0
with tempfile.TemporaryDirectory() as t:
 d=pathlib.Path(t);fd=fixture(d);a=d/'active.pkg';run(fd,'i','1')
 e=T[1];badlist=[
  e[:-1],e+b'x',b'',RELEASES[1],RELEASES[1][144:],
  ticket(2,0,1,signing_key=signer(1)),ticket(2,0,1,magic=b'PZTRN999'),
  ticket(0,0,1),ticket(1,0,1),ticket(2,1,1),ticket(2,0,0),
  ticket(2,0xffffffff,1),ticket(2,2,1),ticket(2,0,1,release=RELEASES[0]),
  e[:88]+RELEASES[1][:80]+bytes(64)+RELEASES[1][144:]
 ]
 # A release authority alone is not an authorization authority.
 import hashlib
 from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
 release_key=Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b'PZ R22-L PUBLIC TEST ONLY 0').digest())
 badlist.append(ticket(2,0,1,signing_key=release_key))
 def reject(b):
  global rejected
  put(d/'bad',b);run(fd,'u','bad',3);active(d,1)
  put(a,b);exchange(fd,code=3);ping(fd,0,3)
  run(fd,'u','2',3);check(a.read_bytes()==b,'invalid current unchanged')
  put(a,T[0]);rejected+=1
 for b in badlist:reject(b)
 # Exhaustive transition header/signature and nested manifest/signature flips, sampled payload.
 for i in range(232*8):
  j=i//8;reject(e[:j]+bytes([e[j]^(1<<(i%8))])+e[j+1:])
 for j in range(232,N,17):reject(e[:j]+bytes([e[j]^1])+e[j+1:])
 # Signed near-overflow state: commit max, refuse wraparound/previous epoch.
 maxseq=2**64-1
 near=ticket(maxseq-1,0,1);last=ticket(maxseq,1,0)
 put(a,near);put(d/'last',last);run(fd,'r','last');check(a.read_bytes()==last,'max committed')
 put(d/'wrap',ticket(0,0,1));run(fd,'u','wrap',3)
 run(fd,'u','2',3);check(a.read_bytes()==last,'max no wrap')
 os.close(fd)
print('PASS',checks-base,'malformation/overflow assertions;',rejected,'malformed objects each rejected by activation, current-state verification and both consumers')
# Interruptions across every operation and retries, root lock and stage substitution.
base=checks
for seq,op in [(1,'i'),(2,'u'),(3,'r')]:
 with tempfile.TemporaryDirectory() as t:
  d=pathlib.Path(t);fd=fixture(d)
  for prev in range(1,seq):run(fd,'i' if prev==1 else 'u',str(prev))
  p=paused(fd,op,str(seq),'lifecycle-before')
  active(d,seq-1);check((d/'stage.pkg').read_bytes()==T[seq-1],'staged full record')
  run(fd,op,str(seq),2);kill(p);active(d,seq-1)
  p=paused(fd,op,str(seq),'lifecycle-after');active(d,seq)
  kill(p);active(d,seq);run(fd,op,str(seq),3);active(d,seq)
  exchange(fd);ping(fd,1-seq%2)
  if seq<9:run(fd,'r' if seq%2==0 else 'u',str(seq+1));active(d,seq+1)
  os.close(fd)
with tempfile.TemporaryDirectory() as t:
 d=pathlib.Path(t);fd=fixture(d);run(fd,'i','1')
 a=d/'active.pkg';stage=d/'stage.pkg'
 for bad in (T[3],T[0],T[1][:-1],T[1][:24]+bytes(64)+T[1][88:]):
  p=paused(fd,'u','2','lifecycle-before');put(stage,bad);resume(p,2);active(d,1);check(not stage.exists(),'stage cleared')
 # Replace candidate after verification; exact authenticated snapshot wins.
 p=paused(fd,'u','2','lifecycle-verified');put(d/'2',T[3]);resume(p);active(d,2)
 # Native consumer retains authenticated snapshot across valid rollback.
 p=sp.Popen([R/'exchange-snapshot',str(fd),'a'],pass_fds=(fd,),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
 stop(p);run(fd,'r','3');active(d,3)
 os.kill(p.pid,signal.SIGCONT);o,e=p.communicate(frame(b'abc'),timeout=4)
 check((p.returncode,o,e)==(0,expected(b'abc'),b''),'consumer snapshot')
 # Restore the old candidate before actually testing stale ticket replay.
 put(d/'2',T[1]);run(fd,'u','2',3);active(d,3)
 # Document the fundamental excluded case with actual evidence: restoring entire signed state rolls back the epoch.
 put(a,T[0]);put(d/'2',T[1]);run(fd,'u','2');active(d,2)
 print('OBSERVED LIMITATION: full trusted-state restoration permits replay; external monotonic anchor required.')
 os.close(fd)
print('PASS',checks-base,'interruption/snapshot/limitation assertions;',checks,'total assertions')

# Descriptor policy, real transfers over diverse lengths, kernel failure tests.
base=checks
with tempfile.TemporaryDirectory() as t:
 d=pathlib.Path(t);fd=fixture(d);run(fd,'i','1');a=d/'active.pkg'
 for name in ('','..','./2','active.pkg','stage.pkg','/etc/passwd','a'*65,'x y'):
  run(fd,'u',name,3);active(d,1)
 for mode in (0o644,0o660,0o700,0o000):
  (d/'2').chmod(mode);run(fd,'u','2',3);active(d,1)
 (d/'2').chmod(0o600);(d/'sym').symlink_to(d/'2');os.link(d/'2',d/'hard')
 run(fd,'u','sym',3);run(fd,'u','hard',3);(d/'hard').unlink();os.mkfifo(d/'fifo');run(fd,'u','fifo',3)
 # Fail the manager syscall after dynamic initialization (not the dynamic loader).
 import ctypes as C,errno
 libc=C.CDLL(None,use_errno=True)
 class Insn(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint)]
 class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Insn))]
 def deny(nr):
  ins=(Insn*4)(Insn(0x20,0,0,0),Insn(0x15,0,1,nr),Insn(6,0,0,0x50000|errno.EPERM),Insn(6,0,0,0x7fff0000))
  prog=Prog(len(ins),ins)
  def apply():
   if libc.prctl(38,1,0,0,0)!=0 or libc.prctl(22,2,C.byref(prog),0,0)!=0:os._exit(77)
  return apply
 for nr,status in ((437,3),(316,2),(74,2)):
  p=sp.run(cmd(fd,'u','2'),pass_fds=(fd,),preexec_fn=deny(nr),timeout=4)
  if p.returncode==77:print('SKIP seccomp injection',nr)
  else:check(p.returncode==status,('syscall deny',nr,p.returncode));active(d,1)
 rng=random.Random(2214)
 for seq in (1,2):
  if seq==2:run(fd,'u','2')
  for n in (0,1,7,4095,4096,4097,65536,1048575,1048576):
   b=rng.randbytes(n)
   for mode in ('a','b','f'):exchange(fd,b,mode)
  ping(fd,1-seq%2)
 os.close(fd)
print('PASS',checks-base,'descriptor/syscall/transfer assertions;',checks,'FINAL total assertions')
