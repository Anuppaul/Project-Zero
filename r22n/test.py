"""Real ELF lifecycle acceptance; Python is the external test harness."""
import os,pathlib,subprocess,tempfile,signal,time,shutil,hashlib
R=pathlib.Path(__file__).resolve().parent; P=R.parent
V0=(P/'r22h/network-sdk.bin').read_bytes();V1=(P/'r22j/network-sdk-v1.1.bin').read_bytes()
E0=(P/'r22l/v0.manifest').read_bytes()+V0;E1=(P/'r22l/v1.manifest').read_bytes()+V1
RAW0,RAW1=V0,V1
V0,V1=E0,E1
count=0
def check(ok,label):
 global count
 assert ok,label
 count+=1
def write(p,b=E0,mode=0o600):
 p.write_bytes(b);p.chmod(mode)
def cmd(fd,op,name,exe='lifecycle'):
 return [str(R/exe),str(fd),op,str(name)]
def run(fd,op,name,expected=0,exe='lifecycle'):
 r=subprocess.run(cmd(fd,op,name,exe),pass_fds=(fd,),timeout=3,capture_output=True)
 check(r.returncode==expected,(op,name,r.returncode,expected,r.stderr))
def stopped(fd,op,name,exe='lifecycle-before'):
 p=subprocess.Popen(cmd(fd,op,name,exe),pass_fds=(fd,))
 deadline=time.monotonic()+3
 while time.monotonic()<deadline:
  pid,status=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
  if pid:
   assert os.WIFSTOPPED(status),(pid,status)
   return p
  time.sleep(.002)
 p.kill();p.wait();raise AssertionError("checkpoint timeout")
def resume(p,expected):
 os.kill(p.pid,signal.SIGCONT);check(p.wait(timeout=3)==expected,('resume',expected))
def openroot(d):return os.open(d,os.O_DIRECTORY|os.O_RDONLY)
with tempfile.TemporaryDirectory() as tmp:
 d=pathlib.Path(tmp)/'root';d.mkdir(mode=0o700);other=pathlib.Path(tmp)/'outside';other.mkdir(mode=0o700)
 write(other/'p');write(d/'old');write(d/'new',E1,0o400);fd=openroot(d)
 for name in ('','.', '..','../outside/p','/etc/passwd',str(other/'p'),'old/','./old','x//old','x y','x\\y','é','a'*65,'active.pkg','stage.pkg','a\n','a\t'):
  run(fd,'i',name,3)
 for name in ('a'*64,'a-B_3.pkg','.hidden'):
  write(d/name);run(fd,'i',name);check((d/'active.pkg').read_bytes()==V0,name);(d/'active.pkg').unlink()
 (d/'sym').symlink_to(other/'p');(d/'abs').symlink_to('/dev/null');(d/'dir').mkdir();os.mkfifo(d/'fifo');os.link(d/'old',d/'hard')
 for name in ('sym','abs','dir','fifo','hard','missing'):
  run(fd,'i',name,3)
 (d/'hard').unlink()
 import socket
 try: sock=socket.socket(socket.AF_UNIX)
 except PermissionError:print('Unix socket inode: SKIP (socket syscall blocked)')
 else:
  sock.bind(str(d/'sock'));run(fd,'i','sock',3);sock.close()
 for mode in (0o644,0o660,0o700,0o000,0o4600,0o200):
  (d/'old').chmod(mode);run(fd,'i','old',3)
 (d/'old').chmod(0o600)
 for mode in (0o755,0o770,0o500,0o1700):
  d.chmod(mode);run(fd,'i','old',3)
 d.chmod(0o700)
 try:
  os.chown(d/'old',65534,-1)
 except OSError:print('foreign file UID: SKIP (no chown permission)')
 else:
  run(fd,'i','old',3);os.chown(d/'old',os.geteuid(),-1)
 try:os.chown(d,65534,-1)
 except OSError:print('foreign root UID: SKIP (no chown permission)')
 else:
  run(fd,'i','old',3);os.chown(d,os.geteuid(),-1)
 with open(d/'old','rb') as f:run(f.fileno(),'i','old',3)
 for m in ('-1','0','2','2147483648','99999999999','x',''):
  q=subprocess.run([str(R/'lifecycle'),m,'i','old']);check(q.returncode==1,m)
 write(d/'unsigned',RAW0);run(fd,'i','unsigned',3);check(not (d/'active.pkg').exists(),'unsigned install rejected')
 run(fd,'i','new',3);run(fd,'i','old');check((d/'active.pkg').read_bytes()==V0,'install')
 run(fd,'i','old',3);run(fd,'r','old',3);run(fd,'u','old',3)
 run(fd,'u','new');check((d/'active.pkg').read_bytes()==V1,'update')
 run(fd,'u','new',3);run(fd,'r','unsigned',3);check((d/'active.pkg').read_bytes()==V1,'unsigned rollback rejected');run(fd,'r','old');check((d/'active.pkg').read_bytes()==V0,'rollback')
 # Existing active symlink must never read outside or replace target.
 (d/'active.pkg').unlink();(d/'active.pkg').symlink_to(other/'p')
 run(fd,'u','new',3);run(fd,'i','old',3);check((other/'p').read_bytes()==E0,'outside untouched')
 (d/'active.pkg').unlink();run(fd,'i','old')
 # Root pathname swapped while paused: original descriptor wins.
 p=stopped(fd,'u','new')
 moved=d.with_name('moved');d.rename(moved);d.symlink_to(other,target_is_directory=True)
 run(fd,'u','new',2) # same inherited fd, separate flock OFD
 resume(p,0);check((moved/'active.pkg').read_bytes()==V1,'pinned root')
 check(not (other/'active.pkg').exists(),'no redirect');d.unlink();moved.rename(d)
 run(fd,'r','old')
 write(d/'raw-new',V1)
 # Replace closed stage with symlink, hardlink, FIFO, wrong mode, tampered bytes.
 for variant in ('symlink','hardlink','fifo','mode','tampered','other-version'):
  p=stopped(fd,'u','new');st=d/'stage.pkg';st.unlink()
  if variant=='symlink':st.symlink_to(other/'p')
  elif variant=='hardlink':os.link(d/'raw-new',st)
  elif variant=='fifo':os.mkfifo(st)
  elif variant=='mode':write(st,V1,0o644)
  elif variant=='other-version':write(st,V0)
  else:write(st,V1[:-1]+bytes([V1[-1]^1]))
  resume(p,2);check((d/'active.pkg').read_bytes()==V0,variant);check(not st.exists() and not st.is_symlink(),variant)
 # Snapshot source survives name replacement after staging.
 p=stopped(fd,'u','new');(d/'new').unlink();(d/'new').symlink_to(other/'p');resume(p,0)
 check((d/'active.pkg').read_bytes()==V1,'source replacement');(d/'new').unlink();write(d/'new',E1)
 # Kill before/after atomic commit, then recover.
 for op,name,old,new in [('r','old',V1,V0),('u','new',V0,V1)]:
  p=stopped(fd,op,name);p.kill();check(p.wait()==-signal.SIGKILL,'pre kill');check((d/'active.pkg').read_bytes()==old,'old active')
  p=stopped(fd,op,name,'lifecycle-after');p.kill();check(p.wait()==-signal.SIGKILL,'post kill');check((d/'active.pkg').read_bytes()==new,'new active')
 # Pause after O_PATH validation, rename the inode and swap its original name.
 (d/'active.pkg').unlink()
 write(other/'p',E1)
 p=stopped(fd,'i','old','lifecycle-open')
 (d/'old').rename(d/'held');(d/'old').symlink_to(other/'p')
 resume(p,0);check((d/'active.pkg').read_bytes()==V0,'O_PATH pinned inode')
 (d/'old').unlink();(d/'held').rename(d/'old')

 # Replace the exact source after signature verification but before stage creation.
 p=stopped(fd,'u','new','lifecycle-verified')
 (d/'new').rename(d/'saved');write(d/'new',E0)
 (d/'saved').write_bytes(b'corrupted after snapshot')
 resume(p,0);check((d/'active.pkg').read_bytes()==V1,'immutable authenticated snapshot')
 (d/'saved').unlink();write(d/'new',E1);run(fd,'r','old')
 # Required syscall rejection, after dynamic loader startup (all three are manager syscalls).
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
  q=subprocess.run(cmd(fd,'u','new'),pass_fds=(fd,),preexec_fn=deny(nr),timeout=3)
  if q.returncode==77:print('seccomp injection SKIP:',nr)
  else:
   check(q.returncode==status,('failure injection',nr,q.returncode))
   check((d/'active.pkg').read_bytes()==V0,'failure preserves active')
 # A missing signature cannot activate even an approved raw payload.
 write(d/'bad',RAW1);run(fd,'u','bad',3)
 import sys
 sys.path.insert(0,str(P/'r22l'))
 from vectors import signer,key,public
 msg=E1[:80];other=signer(1);wrong=msg[:8]+public(other)+msg[40:]
 for bad in [b'',E1[:-1],E1+b'x',E1[:144],E1[:144]+RAW0,
             msg+other.sign(msg)+RAW1,wrong+other.sign(wrong)+RAW1,msg+bytes(64)+RAW1,
             msg+E0[80:144]+RAW1]:
  write(d/'bad',bad);run(fd,'u','bad',3);check((d/'active.pkg').read_bytes()==V0,'old retained')
 for offset in (0,8,40,41,44,48,79):
  m=bytearray(msg);m[offset]^=1;m=bytes(m)
  write(d/'bad',m+key.sign(m)+RAW1);run(fd,'u','bad',3)
 for i in range(144*8):
  j=i//8;bad=E1[:j]+bytes([E1[j]^(1<<(i%8))])+E1[j+1:]
  write(d/'bad',bad);run(fd,'u','bad',3)
  check((d/'active.pkg').read_bytes()==V0,'mutation preserved active')
 for j in range(144,len(E1),17):
  bad=E1[:j]+bytes([E1[j]^1])+E1[j+1:]
  write(d/'bad',bad);run(fd,'u','bad',3)
  check((d/'active.pkg').read_bytes()==V0,'payload mutation preserved active')
 check(not (d/'stage.pkg').exists(),'no stage after reject')
 os.close(fd)
print('PASS',count,'assertions; 1152 manifest/signature bit mutations and 373 payload byte mutations of update envelope')

# Independent consumers must validate the persisted envelope before invoking exports.
import struct,socket,random
def fnv(data):
 h=14695981039346656037
 for b in data:h=((h^b)*1099511628211)&0xffffffffffffffff
 return h
def frame(data):return struct.pack('<Q',len(data))+data
def want(data):return struct.pack('<QQ',len(data),fnv(data))+data
def exchange(fd,data=b'abc',mode='a',code=0,exe='exchange'):
 p=subprocess.run([R/exe,str(fd),mode],input=frame(data),pass_fds=(fd,),capture_output=True,timeout=4)
 check((p.returncode,p.stdout,p.stderr)==(code,want(data) if code==0 else b'',b''),('exchange',p.returncode,code))
def ping(fd,minor,code=0):
 a,b=socket.socketpair()
 p=subprocess.Popen([R/'ping',str(fd),str(a.fileno())],pass_fds=(fd,a.fileno()),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 a.close()
 with b:
  b.settimeout(3);wire=b''
  while x:=b.recv(1024):wire+=x
  body=b'PZ-PING-1'
  if code==0:
   check(wire==b'PZE1\x01\x01\x00\x00'+frame(body),'ping wire')
   b.sendall(b'PZE1\x01\x02\x00\x00'+struct.pack('<QQ',len(body),fnv(body)));b.shutdown(socket.SHUT_WR)
  else:check(wire==b'','no network data for unapproved active')
  out,err=p.communicate(timeout=4)
  check((p.returncode,out,err)==(code,struct.pack('<IQ',minor,fnv(body)) if code==0 else b'',b''),('ping',p.returncode,out,err))
before=count;rejects=0
with tempfile.TemporaryDirectory() as tmp:
 d=pathlib.Path(tmp);fd=openroot(d);active=d/'active.pkg';write(d/'old',E0);write(d/'new',E1)
 rng=random.Random(22012)
 for op,name,minor,e in [('i','old',0,E0),('u','new',1,E1),('r','old',0,E0)]:
  run(fd,op,name);check(active.read_bytes()==e,'entire active envelope')
  for n in (0,1,7,4095,4096,4097,65536,1048575,1048576):
   data=rng.randbytes(n)
   for mode in ('a','b','f'):exchange(fd,data,mode)
  ping(fd,minor)
 # Current active authentication, even when candidate is valid.
 for bad in (RAW0,RAW1,E0[:-1],E0+b'x',E0[:144]+RAW1,E0[:80]+bytes(64)+RAW0,E0[:80]+E1[80:144]+RAW0,b''):
  write(active,bad);exchange(fd,code=3);ping(fd,0,3);run(fd,'u','new',3);check(active.read_bytes()==bad,'invalid active retained');rejects+=1
 for e in (E0,E1):
  for i in range(144*8):
   j=i//8;bad=e[:j]+bytes([e[j]^(1<<(i%8))])+e[j+1:]
   write(active,bad);exchange(fd,code=3);ping(fd,0,3);rejects+=1
  for j in range(144,len(e),17):
   bad=e[:j]+bytes([e[j]^1])+e[j+1:]
   write(active,bad);exchange(fd,code=3);ping(fd,0,3);rejects+=1
 # Both readers reject wrong mode, symlink, hardlink, FIFO, missing.
 write(active,E0,0o644);exchange(fd,code=3);ping(fd,0,3);active.unlink()
 for kind in ('symlink','hardlink','fifo','missing'):
  if kind=='symlink':active.symlink_to(d/'old')
  elif kind=='hardlink':os.link(d/'old',active)
  elif kind=='fifo':os.mkfifo(active)
  exchange(fd,code=3);ping(fd,0,3)
  if kind!='missing':active.unlink()
 # A running consumer retains its private authenticated snapshot even after a valid replacement.
 run(fd,'i','old')
 p=subprocess.Popen([R/'exchange-snapshot',str(fd),'a'],pass_fds=(fd,),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 deadline=time.monotonic()+3
 while time.monotonic()<deadline:
  pid,status=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
  if pid:check(os.WIFSTOPPED(status),'consumer checkpoint');break
  time.sleep(.002)
 else:p.kill();p.wait();raise AssertionError('consumer checkpoint timeout')
 run(fd,'u','new');check(active.read_bytes()==E1,'atomic update while reader paused')
 # Corrupt the new active pathname after snapshot; consumer must still finish.
 write(active,b'corrupt')
 os.kill(p.pid,signal.SIGCONT);out,err=p.communicate(frame(b'abc'),timeout=4)
 check((p.returncode,out,err)==(0,want(b'abc'),b''),'authenticated reader survived replacement')
 exchange(fd,code=3);ping(fd,0,3)
 os.close(fd)
print('PASS',count-before,'consumer/integration assertions;',rejects,'malformed active cases rejected by BOTH consumers;',count,'total assertions')
