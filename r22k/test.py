"""Real ELF lifecycle acceptance; Python is the external test harness."""
import os,pathlib,subprocess,tempfile,signal,time,shutil,hashlib
R=pathlib.Path(__file__).resolve().parent; P=R.parent
V0=(P/'r22h/network-sdk.bin').read_bytes();V1=(P/'r22j/network-sdk-v1.1.bin').read_bytes()
count=0
def check(ok,label):
 global count
 assert ok,label
 count+=1
def write(p,b=V0,mode=0o600):
 p.write_bytes(b);p.chmod(mode)
def cmd(fd,op,name,exe='lifecycle'):
 return [str(R/exe),str(fd),op,str(name)]
def run(fd,op,name,expected=0,exe='lifecycle'):
 r=subprocess.run(cmd(fd,op,name,exe),pass_fds=(fd,),timeout=3,capture_output=True)
 check(r.returncode==expected,(op,name,r.returncode,expected,r.stderr))
def stopped(fd,op,name,exe='lifecycle-before'):
 p=subprocess.Popen(cmd(fd,op,name,exe),pass_fds=(fd,))
 pid,status=os.waitpid(p.pid,os.WUNTRACED)
 assert os.WIFSTOPPED(status),(pid,status)
 return p
def resume(p,expected):
 os.kill(p.pid,signal.SIGCONT);check(p.wait(timeout=3)==expected,('resume',expected))
def openroot(d):return os.open(d,os.O_DIRECTORY|os.O_RDONLY)
with tempfile.TemporaryDirectory() as tmp:
 d=pathlib.Path(tmp)/'root';d.mkdir(mode=0o700);other=pathlib.Path(tmp)/'outside';other.mkdir(mode=0o700)
 write(other/'p');write(d/'old');write(d/'new',V1,0o400);fd=openroot(d)
 for name in ('','.', '..','../outside/p','/etc/passwd',str(other/'p'),'old/','./old','x//old','x y','x\\y','é','a'*65,'active.pkg','stage.pkg','a\n','a\t'):
  run(fd,'i',name,3)
 for name in ('a'*64,'a-B_3.pkg','.hidden'):
  write(d/name);run(fd,'i',name);check((d/'active.pkg').read_bytes()==V0,name);(d/'active.pkg').unlink()
 (d/'sym').symlink_to(other/'p');(d/'abs').symlink_to('/dev/null');(d/'dir').mkdir();os.mkfifo(d/'fifo');os.link(d/'old',d/'hard')
 for name in ('sym','abs','dir','fifo','hard','old','missing'):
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
 run(fd,'i','new',3);run(fd,'i','old');check((d/'active.pkg').read_bytes()==V0,'install')
 run(fd,'i','old',3);run(fd,'r','old',3);run(fd,'u','old',3)
 run(fd,'u','new');check((d/'active.pkg').read_bytes()==V1,'update')
 run(fd,'u','new',3);run(fd,'r','old');check((d/'active.pkg').read_bytes()==V0,'rollback')
 # Existing active symlink must never read outside or replace target.
 (d/'active.pkg').unlink();(d/'active.pkg').symlink_to(other/'p')
 run(fd,'u','new',3);run(fd,'i','old',3);check((other/'p').read_bytes()==V0,'outside untouched')
 (d/'active.pkg').unlink();run(fd,'i','old')
 # Root pathname swapped while paused: original descriptor wins.
 p=stopped(fd,'u','new')
 moved=d.with_name('moved');d.rename(moved);d.symlink_to(other,target_is_directory=True)
 run(fd,'u','new',2) # same inherited fd, separate flock OFD
 resume(p,0);check((moved/'active.pkg').read_bytes()==V1,'pinned root')
 check(not (other/'active.pkg').exists(),'no redirect');d.unlink();moved.rename(d)
 run(fd,'r','old')
 # Replace closed stage with symlink, hardlink, FIFO, wrong mode, tampered bytes.
 for variant in ('symlink','hardlink','fifo','mode','tampered'):
  p=stopped(fd,'u','new');st=d/'stage.pkg';st.unlink()
  if variant=='symlink':st.symlink_to(other/'p')
  elif variant=='hardlink':os.link(d/'new',st)
  elif variant=='fifo':os.mkfifo(st)
  elif variant=='mode':write(st,V1,0o644)
  else:write(st,V1[:-1]+bytes([V1[-1]^1]))
  resume(p,2);check((d/'active.pkg').read_bytes()==V0,variant);check(not st.exists() and not st.is_symlink(),variant)
 # Snapshot source survives name replacement after staging.
 p=stopped(fd,'u','new');(d/'new').unlink();(d/'new').symlink_to(other/'p');resume(p,0)
 check((d/'active.pkg').read_bytes()==V1,'source replacement');(d/'new').unlink();write(d/'new',V1)
 # Kill before/after atomic commit, then recover.
 for op,name,old,new in [('r','old',V1,V0),('u','new',V0,V1)]:
  p=stopped(fd,op,name);p.kill();check(p.wait()==-signal.SIGKILL,'pre kill');check((d/'active.pkg').read_bytes()==old,'old active')
  p=stopped(fd,op,name,'lifecycle-after');p.kill();check(p.wait()==-signal.SIGKILL,'post kill');check((d/'active.pkg').read_bytes()==new,'new active')
 # Pause after O_PATH validation, rename the inode and swap its original name.
 (d/'active.pkg').unlink()
 p=stopped(fd,'i','old','lifecycle-open')
 (d/'old').rename(d/'held');(d/'old').symlink_to(other/'p')
 os.kill(p.pid,signal.SIGCONT)
 _,status=os.waitpid(p.pid,os.WUNTRACED);check(os.WIFSTOPPED(status),'stage descriptor pause')
 resume(p,0);check((d/'active.pkg').read_bytes()==V0,'O_PATH pinned inode')
 (d/'old').unlink();(d/'held').rename(d/'old')
 # Standalone loader ABI accepts both exact pins, private snapshot remains stable.
 import ctypes as C,mmap
 raw=(R/'loader.bin').read_bytes();mem=mmap.mmap(-1,len(raw),prot=3);mem.write(raw)
 addr=C.addressof(C.c_char.from_buffer(mem));libc=C.CDLL(None,use_errno=True)
 libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];libc.munmap.argtypes=[C.c_void_p,C.c_size_t]
 check(libc.mprotect(addr,len(raw),5)==0,'loader executable')
 load=C.CFUNCTYPE(C.c_void_p,C.c_int,C.c_char_p)(addr)
 for n,want in ((b'old',V0),(b'new',V1)):
  ptr=load(fd,n);check(ptr and C.string_at(ptr,len(want))==want,'raw loader exact snapshot')
  check(libc.munmap(ptr,8192)==0,'unmap')
 for n in (b'../outside/p',b'sym',b'fifo',b'dir',b'bad',b'a'*65,b'.',b'..'):
  check(not load(fd,n),('raw reject',n))
 check(not load(-1,b'old'),'invalid root fd')
 mem.close()
 # Fail required syscalls closed (no permissive fallback); independent BPF filter.
 import errno
 class Insn(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint)]
 class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Insn))]
 def deny(nr,arg=None):
  if arg is None:ins=(Insn*4)(Insn(0x20,0,0,0),Insn(0x15,0,1,nr),Insn(6,0,0,0x50000|errno.EPERM),Insn(6,0,0,0x7fff0000))
  else:ins=(Insn*6)(Insn(0x20,0,0,0),Insn(0x15,0,3,nr),Insn(0x20,0,0,16),Insn(0x15,0,1,arg),Insn(6,0,0,0x50000|errno.EPERM),Insn(6,0,0,0x7fff0000))
  prog=Prog(len(ins),ins)
  def apply():
   if libc.prctl(38,1,0,0,0)!=0 or libc.prctl(22,2,C.byref(prog),0,0)!=0:os._exit(77)
  return apply
 for nr,arg in ((437,None),(257,0xffffff9c),(10,None)):
  r=subprocess.run(cmd(fd,'u','new'),pass_fds=(fd,),preexec_fn=deny(nr,arg),timeout=3)
  if r.returncode==77:print('seccomp injection SKIP:',nr)
  else:check(r.returncode==3,('required syscall failed',nr,r.returncode));check((d/'active.pkg').read_bytes()==V0,'failure preserves active')
 # Exact tamper corpus: every byte of each approved source, one bit changed.
 bad=d/'bad'
 for b,op in ((V0,'i'),(V1,'u')):
  if op=='i':(d/'active.pkg').unlink()
  for i in range(len(b)):
   write(bad,b[:i]+bytes([b[i]^1])+b[i+1:]);run(fd,op,'bad',3)
  if op=='i':run(fd,'i','old')
 check((d/'active.pkg').read_bytes()==V0,'tamper never activated')
 os.close(fd)
print('PASS',count,'assertions; 12670 byte mutations')
