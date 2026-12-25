"""Independent HMAC oracle, native published candidate and real failure probes."""
import csv,fcntl,hmac,os,pathlib,shutil,signal,stat,struct,subprocess as sp,sys,tempfile,time
from layout import *
EXE=R/'dbes-activate'
COMP,PLAIN,DIRS,FILES=C.bundle()
rows=[]
def ok(name):rows.append((name,'PASS'))
def sealed(key,seals=15):
 fd=os.memfd_create('lab-key',os.MFD_ALLOW_SEALING);os.write(fd,key)
 if seals:fcntl.fcntl(fd,1033,seals)
 return fd
def handles(p,key,seals=15):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);assert fd==3
 k=sealed(key,seals);assert k==4
 return fd,k
def call(p,cmd,key,data=b'',want=None,exe=EXE,seals=15,pre=None,prefix=()):
 fd,k=handles(p,key,seals)
 try:
  r=sp.run([*prefix,exe,cmd],input=data,capture_output=True,pass_fds=(3,4),env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin'},preexec_fn=pre,timeout=35)
  assert r.returncode==(1 if want is None else 0) and r.stdout==(b'' if want is None else want) and r.stderr==b'',(cmd,r.returncode,r.stdout[:100],r.stderr)
  return r
 finally:os.close(k);os.close(fd)
def body(p,g,active,root=None):
 x=p.stat();y=(root or p/C.DEST).stat() if active else None
 return struct.pack('<8s6Q',MAGIC,g,active,x.st_dev,x.st_ino,y.st_dev if y else 0,y.st_ino if y else 0)+bytes.fromhex(C.CHASH)
def sign(b,key):assert len(b)==BODY;return b+hmac.digest(key,b,'sha256')
def record(p,g,a,key,root=None):return sign(body(p,g,a,root),key)
def publish(p):
 fd=os.open(p,os.O_DIRECTORY);assert fd==3
 try:
  for c,b in [('stage',COMP),('publish',b'')]:
   q=sp.run([ROOT/'r28b/dbes-deploy',c],input=b,capture_output=True,pass_fds=(3,),timeout=35);assert q.returncode==0,q
 finally:os.close(fd)
def mutate(b,i):return b[:i]+bytes([b[i]^1])+b[i+1:]
def setq(b,offset,val):return b[:offset]+struct.pack('<Q',val)+b[offset+8:]
def snapshot(p):
 return {str(q.relative_to(p)):(q.lstat().st_mode,q.lstat().st_ino,q.lstat().st_nlink,q.read_bytes() if stat.S_ISREG(q.lstat().st_mode) else os.readlink(q) if q.is_symlink() else None) for q in p.rglob('*')}
def stopped(p,exe,cmd,key,data):
 fd,k=handles(p,key)
 try:
  with tempfile.TemporaryFile() as inp:
   inp.write(data);inp.seek(0)
   child=sp.Popen([exe,cmd],stdin=inp,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(3,4),env={})
   try:
    end=time.monotonic()+15
    while time.monotonic()<end:
     pid,st=os.waitpid(child.pid,os.WUNTRACED|os.WNOHANG)
     if pid:assert os.WIFSTOPPED(st),(cmd,st);break
     time.sleep(.005)
    else:raise AssertionError('probe not stopped')
    # Another independently opened parent must not pass lock while held.
    r=sp.run([EXE,'status'],pass_fds=(3,4),capture_output=True,timeout=5);assert r.returncode==1
    child.kill();assert child.wait(timeout=5)==-signal.SIGKILL
   finally:
    if child.poll() is None:child.kill();child.wait()
    child.stdout.close();child.stderr.close()
 finally:os.close(k);os.close(fd)
# External seccomp injection from prior test methodology, not part of runtime.
import ctypes as CT
class Filter(CT.Structure):_fields_=[('code',CT.c_ushort),('jt',CT.c_ubyte),('jf',CT.c_ubyte),('k',CT.c_uint32)]
class Prog(CT.Structure):_fields_=[('len',CT.c_ushort),('filter',CT.POINTER(Filter))]
def deny(*nums):
 ins=[(0x20,0,0,4),(0x15,1,0,0xc000003e),(0x06,0,0,0x00050001),(0x20,0,0,0)]
 for n in nums:ins += [(0x15,0,1,n),(0x06,0,0,0x00050001)]
 ins.append((0x06,0,0,0x7fff0000));arr=(Filter*len(ins))(*(Filter(*x) for x in ins));p=Prog(len(ins),arr);lib=CT.CDLL(None)
 if lib.prctl(38,1,0,0,0) or lib.prctl(22,2,CT.byref(p),0,0):os._exit(77)
def main():
 key=os.urandom(32);wrong=bytes(x^1 for x in key)
 with tempfile.TemporaryDirectory() as td:
  base=pathlib.Path(td);p=base/'parent';p.mkdir(mode=0o700);d=p/C.DEST;state=p/STATE;pending=p/PENDING
  call(p,'status',key,want=b'EMPTY\n');call(p,'core-version',key);call(p,'rollback',key,record(p,2,0,key));ok('initial-inactive')
  for n in (0,1,31,33,64):call(p,'status',b'x'*n);ok('wrong-key-size-'+str(n))
  for seals in (0,1,3,7,14):call(p,'status',key,seals=seals);ok('missing-seals-'+str(seals))
  p.chmod(0o755);call(p,'status',key);p.chmod(0o700);ok('private-parent-mode')
  call(p,'bad-command',key);ok('unknown-command')
  # Actual R28-B deployment, not fabricated directory.
  publish(p);a=record(p,1,1,key);r=record(p,2,0,key)
  before=snapshot(p);call(p,'activate',wrong,a);call(p,'activate',key,a[:-1]);call(p,'activate',key,a+b'x');call(p,'activate',key,b'');assert snapshot(p)==before;ok('wrong-key-and-framing')
  for i in range(N):
   call(p,'activate',key,mutate(a,i));assert not state.exists() and not pending.exists();ok('request-byte-'+str(i))
  # Even correctly authenticated malformed semantics must fail.
  for label,b in [('magic',mutate(a[:BODY],0)),('pin',mutate(a[:BODY],56)),('zero-gen',setq(a[:BODY],8,0)),('high-gen',setq(a[:BODY],8,2**63)),('stale-future',setq(a[:BODY],8,3)),('parity',setq(a[:BODY],16,0)),('active-range',setq(a[:BODY],16,3)),('parent-dev',mutate(a[:BODY],24)),('parent-ino',mutate(a[:BODY],32)),('root-dev',mutate(a[:BODY],40)),('root-ino',mutate(a[:BODY],48)),('root-zero',setq(a[:BODY],48,0))]:
   call(p,'activate',key,sign(b,key));assert not state.exists();ok('signed-invalid-'+label)
  q=base/'other';q.mkdir(mode=0o700);call(q,'activate',key,a);ok('cross-parent-replay')
  for name,(_,n,m,digest) in FILES.items():
   q=d/name;b=q.read_bytes();q.write_bytes(mutate(b,0) if b else b'x')
   call(p,'activate',key,a);assert not state.exists();q.write_bytes(b);ok('target-mutation-'+name)
  for name in DIRS[1:]:
   q=d/name;q.chmod(0o700);call(p,'activate',key,a);q.chmod(0o755);ok('target-dir-mode-'+name)
  q=d/next(iter(FILES));b=q.read_bytes();m=stat.S_IMODE(q.stat().st_mode)
  q.unlink();q.symlink_to('/dev/null');call(p,'activate',key,a);q.unlink();q.write_bytes(b);q.chmod(m);ok('target-symlink')
  (d/'foreign').write_text('x');call(p,'activate',key,a);(d/'foreign').unlink();ok('target-extra')
  # Untrusted pending namespace is not touched; valid bounded residue only after auth.
  pending.symlink_to('/dev/null');call(p,'activate',key,a);assert pending.is_symlink();pending.unlink();ok('unsafe-pending')
  pending.write_bytes(b'x');pending.chmod(0o600);call(p,'activate',wrong,a);assert pending.read_bytes()==b'x';ok('auth-before-cleanup')
  call(p,'activate',key,a,want=a);assert state.read_bytes()==a and stat.S_IMODE(state.stat().st_mode)==0o600 and not pending.exists();ok('activate-atomic')
  call(p,'status',key,want=a);call(p,'status',wrong);call(p,'activate',key,a);call(p,'rollback',key,record(p,4,0,key));ok('state-auth-and-replay')
  for offset in (40,48):
   call(p,'rollback',key,sign(setq(r[:BODY],offset,1),key));assert state.read_bytes()==a;ok('rollback-nonzero-root-'+str(offset))
  call(p,'core-version',wrong);ok('core-wrong-authority')
  call(p,'status',key,want=a,pre=lambda:deny(316,263,74));assert state.read_bytes()==a;ok('status-mutation-syscalls-denied')
  for i in range(N):
   state.write_bytes(mutate(a,i));call(p,'status',key);call(p,'rollback',key,r);state.write_bytes(a);ok('state-byte-'+str(i))
  # Actual active Core native consumer uses sealed bytes, fixed arguments.
  call(p,'core-version',key,want=b'Project Zero DBES Core 1.0.0-lab linux-x86_64\n');ok('active-core-version')
  call(p,'core-catalog',key,want=(d/'r25g/manifest.json').read_bytes());ok('active-core-catalog')
  call(p,'core-build',key,(d/'r25g/fixtures/forward.pzir').read_bytes(),(d/'r25g/fixtures/streamdigest-v2.elf').read_bytes());ok('active-core-build')
  sample=(d/'r27a/fixtures/v2.elf').read_bytes();expected=sp.run([d/'r25g/pz-core','inspect'],input=sample,capture_output=True,check=True).stdout
  call(p,'core-inspect',key,sample,expected);ok('active-core-inspect')
  # Isolate manager and published target with no dynamic libraries or /proc.
  jail=base/'jail';jail.mkdir();shutil.copy2(EXE,jail/'manager')
  call(p,'core-version',key,want=b'Project Zero DBES Core 1.0.0-lab linux-x86_64\n',exe='/manager',prefix=('unshare','-Urnpf','--kill-child','chroot',str(jail)));ok('active-sealed-core-chroot')
  call(p,'core-build',key,(d/'r25g/fixtures/forward.pzir').read_bytes(),(d/'r25g/fixtures/streamdigest-v2.elf').read_bytes(),exe='/manager',prefix=('unshare','-Urnpf','--kill-child','chroot',str(jail)));ok('active-sealed-build-chroot')
  state.chmod(0o644);call(p,'status',key);call(p,'rollback',key,r);state.chmod(0o600);ok('state-mode')
  other=base/'hardlink';os.link(state,other);call(p,'status',key);call(p,'rollback',key,r);other.unlink();ok('state-single-link')
  st_backup=base/'state-backup';state.rename(st_backup);state.symlink_to(st_backup);call(p,'status',key);call(p,'rollback',key,r);state.unlink();st_backup.rename(state);ok('state-symlink')
  # Corrupt active payload blocks status/launch but explicit rollback remains possible.
  q=d/'r25g/pz-core';b=q.read_bytes();q.write_bytes(mutate(b,0));call(p,'status',key);call(p,'core-version',key)
  call(p,'rollback',key,r,want=r);assert q.read_bytes()!=b;call(p,'status',key,want=r);call(p,'core-version',key);q.write_bytes(b);ok('rollback-corrupt-active')
  # Fresh activation after rollback, monotonic generations, original release retained.
  g=2
  for point in ('created','written','file-synced','before-rename','after-rename','after-sync'):
   for cmd in ('activate','rollback'):
    nxt=record(p,g+1,1 if cmd=='activate' else 0,key);old=state.read_bytes();probe=base/point;probe.write_bytes(layout(point));probe.chmod(0o755)
    stopped(p,probe,cmd,key,nxt)
    if point in ('after-rename','after-sync'):
     assert state.read_bytes()==nxt;call(p,cmd,key,nxt)
    else:
     assert state.read_bytes()==old and pending.exists();call(p,cmd,key,nxt,want=nxt)
    g+=1;call(p,'status',key,want=nxt);assert not pending.exists();ok('SIGKILL-'+cmd+'-'+point)
  for point in ('fail-file-sync','fail-parent-sync'):
   nxt=record(p,g+1,1,key);probe=base/point;probe.write_bytes(layout(point));probe.chmod(0o755)
   call(p,'activate',key,nxt,exe=probe)
   if point=='fail-file-sync':assert pending.exists();call(p,'activate',key,nxt,want=nxt)
   else:assert state.read_bytes()==nxt;call(p,'activate',key,nxt)
   g+=1;rr=record(p,g+1,0,key);call(p,'rollback',key,rr,want=rr);g+=1;ok(point)
  nxt=record(p,g+1,1,key);old=state.read_bytes()
  call(p,'activate',key,nxt,pre=lambda:deny(316));assert state.read_bytes()==old and pending.exists();ok('rename-syscall-denied')
  call(p,'activate',key,nxt,want=nxt);g+=1
  call(p,'core-version',key,pre=lambda:deny(319));call(p,'core-version',key,pre=lambda:deny(322));ok('sealed-launch-denied')
  call(p,'rollback',key,record(p,g+1,0,key),want=record(p,g+1,0,key));g+=1
  # Missing target rollback: need valid active record, not current directory.
  nxt=record(p,g+1,1,key);call(p,'activate',key,nxt,want=nxt);g+=1
  d.rename(base/'moved');call(p,'status',key);call(p,'core-version',key);rr=record(p,g+1,0,key);call(p,'rollback',key,rr,want=rr);(base/'moved').rename(d);ok('rollback-missing-active')
  vf=C.load('r28a/verify_release.py','verify_final');files,ds,_=vf.check_archive(COMP,C.CHASH);vf.check_tree(d,files,ds);ok('release-exact-after-lifecycle')
 with (pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'run/cases.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['case','result']);w.writerows(rows)
 print(len(rows),'native activation/authentication case groups passed')
if __name__=='__main__':main()
