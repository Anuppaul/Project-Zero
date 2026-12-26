"""External deterministic mutation/fault/lease tests of literal dispatcher."""
import ctypes as CT,csv,fcntl,os,pathlib,signal,stat,subprocess as sp,sys,tempfile,time
from layout import R,ROOT,P,layout,SELECTORS,SOURCES,snapshot_header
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
 raw,plain,dirs,files=P.bundle();modes=P.modes();exe=R/'dbes-host-overlay-admit';boot=ROOT/'r28n/dbes-host-overlay-deploy'
 expected=snapshot_header(files)+b''.join(plain[files[n][0]:files[n][0]+files[n][1]] for n in SOURCES)
 with tempfile.TemporaryDirectory(prefix='.r28o-native-',dir=ROOT) as tmp:
  base=pathlib.Path(tmp);c=base/'overlay';c.mkdir(mode=0o700)
  assert result(run(boot,['stage'],(c,),raw),0,('STAGED '+P.STAGE+'\n').encode())
  assert result(run(boot,['publish'],(c,)),0,('PUBLISHED '+P.DEST+'\n').encode())
  root=c/P.DEST;verified=('VERIFIED '+P.MHASH+'\n').encode()
  check('exact-verified',result(run(exe,['verify'],(c,)),0,verified))
  check('exact-manifest',result(run(exe,['manifest'],(c,)),0,(root/'MANIFEST.json').read_bytes()))
  check('exact-snapshot',result(run(exe,['snapshot'],(c,)),0,expected))
  def reject(case): 
   for selector in SELECTORS:check(case+'-'+selector,result(run(exe,[selector],(c,))))
  for name in files:
   p=root/name;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:])
   try:reject('member-byte-'+name)
   finally:p.write_bytes(b)
  for name in dirs:
   p=root/name;p.chmod(0o755 if modes[name]==0o700 else 0o700)
   try:reject('directory-mode-'+name)
   finally:p.chmod(modes[name])
  p=root/'r28l/dbes-control-run';b=p.read_bytes();mode=stat.S_IMODE(p.stat().st_mode)
  p.chmod(0o644);reject('executable-mode');p.chmod(mode)
  p.unlink();reject('missing-member')
  p.symlink_to('/dev/null');reject('symlink-member');p.unlink()
  os.mkfifo(p,mode);reject('fifo-member');p.unlink()
  p.write_bytes(b);p.chmod(mode)
  link=base/'link';os.link(p,link);reject('hardlink-member');link.unlink()
  p=root/'host/extra';p.write_bytes(b'x');reject('extra-member');p.unlink()
  p=root/'extra';p.mkdir(mode=0o700);reject('extra-directory');p.rmdir()
  p=root/'docs';hidden=base/'hidden';p.rename(hidden);reject('missing-directory');hidden.rename(p)
  (c/P.STAGE).mkdir(mode=0o700);reject('stage-final-ambiguity');(c/P.STAGE).rmdir()
  root.rename(hidden);root.symlink_to(hidden);reject('symlink-root');root.unlink();hidden.rename(root)
  for args in ([],['unknown'],['/bin/sh'],['snapshot','extra'],['snapshotx'],['verify\n']):
   check('selector-'+repr(args),result(run(exe,args,(c,))))
  check('missing-parent-fd',result(run(exe,['snapshot'],())))
  file=base/'regular';file.write_bytes(b'no')
  check('regular-parent-fd',result(run(exe,['snapshot'],(file,))))
  c.chmod(0o755);check('parent-mode',result(run(exe,['snapshot'],(c,))));c.chmod(0o700)
  check('extra-descriptor-closed',result(run(exe,['snapshot'],(c,file)),0,expected))
  for label,n in [('fstat',5),('sigmask',14),('pread',17),('write',1),('fcntl',72),('flock',73),('getdents',217),('openat',257),('fstatat',262),('memfd',319),('close_range',436)]:
   check('denied-'+label,result(run(exe,['snapshot'],(c,),preexec_fn=lambda:deny(n))))
  def lock_test(p):
   fd=os.open(p,os.O_DIRECTORY)
   try:
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return True
    return False
   finally:os.close(fd)
  def pause(mark):
   q=base/('probe-'+mark);q.write_bytes(layout(mark));q.chmod(0o755)
   fs=fds((c,))
   try:z=sp.Popen([q,'snapshot'],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple(fs))
   finally:
    for fd in fs:os.close(fd)
   for _ in range(5000):
    pid,s=os.waitpid(z.pid,os.WUNTRACED|os.WNOHANG)
    if pid:
     assert os.WIFSTOPPED(s) and os.WSTOPSIG(s)==signal.SIGSTOP
     return z
    time.sleep(.002)
   z.kill();z.wait();raise AssertionError('probe timeout')
  def resume(z,code,want=b''):
   z.send_signal(signal.SIGCONT);out,err=z.communicate(timeout=20);assert (z.returncode,out,err)==(code,want,b''),(z.returncode,out[:20],err)
  for mark,name,code in [('after-tree',SOURCES[0],1),('after-first-source',SOURCES[1],1),('after-first-source',SOURCES[0],0),('after-snapshot-seal',SOURCES[2],0)]:
   z=pause(mark);check('held-locks-'+mark+'-'+name,lock_test(c) and lock_test(root))
   p=root/name;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:])
   try:resume(z,code,expected if code==0 else b'');check('checkpoint-'+mark+'-'+name,True)
   finally:p.write_bytes(b)
  for mark in ('after-tree','after-first-source','after-snapshot-seal'):
   z=pause(mark);root.rename(hidden)
   try:resume(z,1);check('root-rebind-'+mark,True)
   finally:hidden.rename(root)
  z=pause('after-snapshot-seal');z.kill();o,e=z.communicate(timeout=20)
  check('kill-before-emission-releases-locks',z.returncode==-signal.SIGKILL and not o and not e and not lock_test(c) and not lock_test(root))
  jail=base/'jail';jail.mkdir();target=jail/exe.name;target.write_bytes(exe.read_bytes());target.chmod(0o755)
  fd=os.open(c,os.O_DIRECTORY)
  try:
   z=sp.run(['unshare','-Urnpf','--kill-child','chroot',str(jail),'/'+exe.name,'snapshot'],pass_fds=(fd,),capture_output=True,timeout=40)
   check('isolated-native-snapshot-no-interpreter-procfs',result(z,0,expected))
  finally:os.close(fd)
  check('final-restored-exact',result(run(exe,['snapshot'],(c,)),0,expected))
 with output.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'native source admission groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
