"""External deterministic mutation/fault/lease tests of literal dispatcher."""
import ctypes as CT,csv,fcntl,os,pathlib,signal,stat,subprocess as sp,sys,tempfile,time
from layout import R,ROOT,P,layout,SELECTORS,RC2
ROWS=[]
def check(n,v):
 assert v,n
 ROWS.append((n,'PASS'))
def fds(paths):
 result=[os.open(p,os.O_RDONLY|os.O_CLOEXEC) for p in paths]
 assert result==list(range(3,3+len(result))),result
 return result
def run(exe,args,paths,data=b'',preexec_fn=None):
 fs=fds(paths)
 try:return sp.run([exe,*args],input=data,capture_output=True,pass_fds=tuple(fs),timeout=20,preexec_fn=preexec_fn)
 finally:
  for d in reversed(fs):os.close(d)
def result(z,code=1,want=b''):return (z.returncode,z.stdout,z.stderr)==(code,want,b'')
class Filter(CT.Structure):_fields_=[('code',CT.c_ushort),('jt',CT.c_ubyte),('jf',CT.c_ubyte),('k',CT.c_uint32)]
class Prog(CT.Structure):_fields_=[('len',CT.c_ushort),('filter',CT.POINTER(Filter))]
def deny(n):
 # Only literal ELF IP range; leave subprocess launch and host harness alone.
 ins=[(0x20,0,0,4),(0x15,1,0,0xc000003e),(0x06,0,0,0x00050001),
      (0x20,0,0,12),(0x15,1,0,0),(0x06,0,0,0x7fff0000),
      (0x20,0,0,8),(0x35,1,0,0x400000),(0x06,0,0,0x7fff0000),
      (0x35,0,1,0x410000),(0x06,0,0,0x7fff0000),(0x20,0,0,0),
      (0x15,0,1,n),(0x06,0,0,0x00050001),(0x06,0,0,0x7fff0000)]
 arr=(Filter*len(ins))(*(Filter(*i) for i in ins));pr=Prog(len(ins),arr)
 lib=CT.CDLL(None,use_errno=True)
 if lib.prctl(38,1,0,0,0) or lib.prctl(22,2,CT.byref(pr),0,0):os._exit(77)
def main(output):
 raw,_,dirs,files=P.bundle();modes=P.modes();exe=R/'dbes-control-run';boot=ROOT/'r28k/dbes-control-deploy'
 with tempfile.TemporaryDirectory(prefix='.r28l-sec-',dir=ROOT) as tmp:
  base=pathlib.Path(tmp);c=base/'control';m=base/'managed';a=base/'anchor';o=base/'output'
  for p in (c,m,a,o):p.mkdir(mode=0o700)
  assert result(run(boot,['stage'],(c,),raw),0,('STAGED '+P.STAGE+'\n').encode())
  assert result(run(boot,['publish'],(c,)),0,('PUBLISHED '+P.DEST+'\n').encode())
  root=c/P.DEST;verified=('VERIFIED '+P.MHASH+'\n').encode()
  def reject(case):
   check(case+'-verify',result(run(exe,['verify'],(c,))))
   check(case+'-delegate',result(run(exe,['rc2-stage'],(c,m),b'external')) and not list(m.iterdir()))
  for name in files:
   p=root/name;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:]);reject('member-byte-'+name);p.write_bytes(b)
  for name in dirs:
   p=root/name;p.chmod(0o755 if modes[name]==0o700 else 0o700);reject('directory-mode-'+name);p.chmod(modes[name])
  p=root/'native/dbes-deploy-rc2';b=p.read_bytes();mode=stat.S_IMODE(p.stat().st_mode)
  p.chmod(0o644);reject('executable-mode');p.chmod(mode)
  p.unlink();reject('missing-member')
  p.symlink_to('/dev/null');reject('symlink-member');p.unlink()
  os.mkfifo(p,mode);reject('fifo-member');p.unlink()
  p.write_bytes(b);p.chmod(mode)
  link=base/'link';os.link(p,link);reject('hardlink-member');link.unlink()
  p=root/'native/extra';p.write_bytes(b'x');reject('extra-member');p.unlink()
  p=root/'extra';p.mkdir(mode=0o700);reject('extra-directory');p.rmdir()
  p=root/'payloads';hidden=base/'hidden';p.rename(hidden);reject('missing-directory');hidden.rename(p)
  (c/P.STAGE).mkdir(mode=0o700);reject('stage-final-ambiguity');(c/P.STAGE).rmdir()
  root.rename(hidden);root.symlink_to(hidden);reject('symlink-root');root.unlink();hidden.rename(root)
  check('tree-restored',result(run(exe,['verify'],(c,)),0,verified))
  for args in ([],['anything'],['/bin/sh'],['verify','extra'],['verifyx'],['author-build-v2\n'],['rc2-stage','--help']):
   check('selector-'+repr(args),result(run(exe,args,(c,m,a,o))))
  for n,paths in [('missing-control',()),('missing-managed',(c,)),('missing-anchor',(c,m)),('missing-output',(c,m,a))]:
   sel={'missing-control':'verify','missing-managed':'rc2-stage','missing-anchor':'transition-status','missing-output':'author-check-output'}[n]
   check(n,result(run(exe,[sel],paths)))
  authorities=[c,m,a,o]
  for i in range(4):
   p=authorities[i];p.chmod(0o755)
   check('authority-mode-'+str(i),result(run(exe,['author-check-output'],authorities)));p.chmod(0o700)
   q=base/'regular';q.write_bytes(b'no')
   paths=authorities.copy();paths[i]=q
   check('authority-regular-'+str(i),result(run(exe,['author-check-output'],paths)));q.unlink()
  for i in range(4):
   for j in range(i+1,4):
    paths=authorities.copy();paths[j]=paths[i]
    check(f'authority-alias-{i}-{j}',result(run(exe,['author-check-output'],paths)))
    for x,y in ((i,j),(j,i)):
     nested=authorities[x]/'nested';nested.mkdir(mode=0o700)
     paths=authorities.copy();paths[y]=nested
     check(f'authority-nested-{x}-{y}',result(run(exe,['author-check-output'],paths)));nested.rmdir()
  check('extra-fd-not-required',result(run(exe,['verify'],(c,m,a,o)),0,verified))
  # Exact upstream native commands fail closed if no managed state exists.
  check('uninitialized-transition-refuses-author',result(run(exe,['author-build-v2'],(c,m,a))))
  for label,n in [('fstat',5),('lseek',8),('sigmask',14),('pread',17),('fcntl',72),('flock',73),('fchmod',91),('getdents',217),('openat',257),('fstatat',262),('dup3',292),('memfd',319),('execveat',322),('close_range',436)]:
   z=run(exe,['rc2-stage'],(c,m),preexec_fn=lambda:deny(n))
   check('denied-'+label,result(z) and not list(m.iterdir()))
  def lock_test(p):
   fd=os.open(p,os.O_DIRECTORY)
   try:
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return True
    return False
   finally:os.close(fd)
  def pause(mark,sel,paths):
   q=base/('probe-'+mark);q.write_bytes(layout(mark));q.chmod(0o755)
   fs=fds(paths)
   try:z=sp.Popen([q,sel],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple(fs))
   finally:
    for fd in reversed(fs):os.close(fd)
   for _ in range(5000):
    pid,s=os.waitpid(z.pid,os.WUNTRACED|os.WNOHANG)
    if pid:
     assert os.WIFSTOPPED(s) and os.WSTOPSIG(s)==signal.SIGSTOP,(mark,s)
     return z
    time.sleep(.002)
   z.kill();z.wait();raise AssertionError('probe timeout')
  def resume(z,code,want=b''):
   z.send_signal(signal.SIGCONT);out,err=z.communicate(timeout=20);assert (z.returncode,out,err)==(code,want,b''),(z.returncode,out,err)
  tool=root/'native/dbes-deploy-rc2';payload=root/RC2
  for item,after,wantcode in [(tool,'after-tree',1),(tool,'after-tool-seal',0),(payload,'after-tool-seal',1),(payload,'after-payload-seal',0)]:
   z=pause(after,'rc2-admit',(c,m));check('held-parent-and-root-'+after+'-'+item.name,lock_test(c) and lock_test(root))
   b=item.read_bytes();item.write_bytes(bytes([b[0]^1])+b[1:])
   try:
    # Exact archived digest, not altered post-seal input.
    import tarfile,hashlib
    with tarfile.open(fileobj=__import__('io').BytesIO(raw),mode='r:gz') as tf:
     wanted=hashlib.sha256(tf.extractfile(RC2).read()).hexdigest()
    resume(z,wantcode,('ADMITTED '+wanted+'\n').encode() if wantcode==0 else b'')
    check('checkpoint-'+after+'-'+item.name,not list(m.iterdir()))
   finally:item.write_bytes(b)
  for mark in ('after-tree','after-tool-seal','after-payload-seal'):
   z=pause(mark,'rc2-stage',(c,m));root.rename(hidden)
   try:resume(z,1);check('root-rebind-'+mark,not list(m.iterdir()))
   finally:hidden.rename(root)
  z=pause('after-payload-seal','rc2-stage',(c,m));z.kill();z.communicate(timeout=20)
  check('interrupted-before-exec',not list(m.iterdir()) and not lock_test(c) and not lock_test(root))
  # Real selected staging uses sealed archive even after its on-disk mutation.
  z=pause('after-payload-seal','rc2-stage',(c,m));b=payload.read_bytes();payload.write_bytes(bytes([b[0]^1])+b[1:])
  try:
   # Derive actual older stage name from prior frozen layout rather than guessing.
   sys.path.insert(0,str(ROOT/'r28h'));sys.modules.pop('layout',None)
   import test as H
   sys.path.pop(0);stage=H.A.STAGE
   resume(z,0,('STAGED '+stage+'\n').encode())
   check('sealed-stage-after-payload-change',(m/stage).is_dir())
  finally:payload.write_bytes(b)
  check('final-tree-restored',result(run(exe,['verify'],(c,)),0,verified))
 with output.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'security and checkpoint groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
