"""External oracle for exact-proof, no-replacement native bundle recovery."""
if not __debug__:raise RuntimeError('Assertions required')
import ctypes as C,os,sys,tempfile,signal,stat,subprocess as sp,importlib.util,resource,socket,array,fcntl,struct,select
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('atomic_oracle',ROOT/'r28ai/test.py')
AI=importlib.util.module_from_spec(spec);spec.loader.exec_module(AI)
H,P,D,E=AI.H,AI.P,AI.D,AI.E
def run(exe,fd,name,proof,code=0,preexec=None,extra=()):
 p,a=P.spawn(exe,[name,proof],fd,preexec=preexec,extra=extra)
 try:P.finish(p,code);assert a.recv(1)==b''
 finally:P.cleanup(p,a)
def place(q,b):
 q.write_bytes(b);q.chmod(0o600)
def same(q,b,st):
 now=q.stat();assert q.read_bytes()==b and (now.st_dev,now.st_ino,now.st_mode,now.st_nlink,now.st_size,now.st_mtime_ns,now.st_ctime_ns)==(st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
def traced(exe,fd,name,proof,mutate):
 # Real kernel seccomp user notification stops the second fsync before
 # execution, permitting a deterministic external race without ptrace.
 c=C.CDLL(None,use_errno=True)
 F,G=H.AG.AF.AD.Filter,H.AG.AF.AD.Prog
 filters=(F*4)(F(0x20,0,0,0),F(0x15,0,1,74),F(6,0,0,0x7fc00000),F(6,0,0,0x7fff0000))
 pr=G(4,filters);a,b=socket.socketpair();a.settimeout(5)
 pid=os.fork()
 if pid==0:
  try:
   a.close()
   if c.prctl(38,1,0,0,0):os._exit(111)
   listener=c.syscall(317,1,8,C.byref(pr))
   if listener<0:os._exit(112)
   b.sendmsg([b'L'],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[listener]))]);os.close(listener);b.close()
   if fd!=4:os.dup2(fd,4)
   else:os.set_inheritable(4,True)
   os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name,name,proof],{})
  except BaseException:os._exit(113)
 listener=None;b.close()
 try:
  msg,anc,_,_=a.recvmsg(1,socket.CMSG_SPACE(4));assert msg==b'L'
  for level,typ,data in anc:
   if level==socket.SOL_SOCKET and typ==socket.SCM_RIGHTS:listener=struct.unpack('i',data[:4])[0]
  assert listener is not None
  for count in range(2):
   assert select.select([listener],[],[],5)[0]
   req=bytearray(80);fcntl.ioctl(listener,0xc0502100,req,True)
   id,tid,flags,nr,arch,ip,arg=struct.unpack_from('<QIIiIQQ',req)
   assert nr==74 and arg==(0 if count==0 else 4),(nr,arg)
   if count==1:mutate()
   fcntl.ioctl(listener,0xc0182101,struct.pack('<QqiI',id,0,0,1))
  _,st=os.waitpid(pid,0);assert os.WIFEXITED(st) and os.WEXITSTATUS(st)==8,st
 finally:
  a.close()
  if listener is not None:os.close(listener)
  try:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
  except ProcessLookupError:pass
def main(exe,report):
 H.T.B.setup_loopback();out=[]
 def ok(n):out.append(n);print(n,flush=True)
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 with tempfile.TemporaryDirectory() as t:
  d=Path(t);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);q=d/'bundle'
  try:
   for mode in ('summary','profile'):
    for kind,rows in [('empty',[]),('mixed',[(1,0,0),(1,10001,1),(0,0,0)]),('max',[(123456,234567,345678)]*3120)]:
     b=H.expected(rows,mode);place(q,b);before=q.stat();proof=b[-128:].hex()
     run(exe,fd,q.name,proof);same(q,b,before);run(exe,fd,q.name,proof);same(q,b,before);q.unlink()
     ok(mode+' '+kind+' exact repeatable resync')
   b=H.expected([(1,0,0),(1,1,1),(0,0,0)],'summary');proof=b[-128:].hex()
   for name in ('','../escape','/absolute','.hidden','a/b','a'*65,'é'):
    run(exe,fd,name,proof,1);P.nofile(d)
   for bad in ('',proof[:-1],proof+'0',proof.upper(),'g'+proof[1:]):
    run(exe,fd,q.name,bad,1);P.nofile(d)
   ok('invalid names and noncanonical proof arguments refused')
   run(exe,fd,q.name,proof,9);P.nofile(d);ok('missing file never created')
   for kind in ('symlink','directory','fifo','hardlink','wrong mode'):
    if kind=='symlink':q.symlink_to('absent')
    elif kind=='directory':q.mkdir()
    elif kind=='fifo':os.mkfifo(q)
    else:
     place(q,b)
     if kind=='hardlink':os.link(q,d/'alias')
     else:q.chmod(0o644)
    before=q.lstat();run(exe,fd,q.name,proof,9);after=q.lstat();assert (before.st_ino,before.st_mode,before.st_nlink)==(after.st_ino,after.st_mode,after.st_nlink)
    if kind=='directory':q.rmdir()
    else:q.unlink()
    if kind=='hardlink':(d/'alias').unlink()
    ok(kind+' refused without replacement')
   place(q,b);before=q.stat()
   for badfd in (None,os.open(q,os.O_RDONLY),os.open(d,os.O_PATH|os.O_DIRECTORY)):
    try:run(exe,badfd,q.name,proof,1);same(q,b,before)
    finally:
     if badfd is not None:os.close(badfd)
   d.chmod(0o770);run(exe,fd,q.name,proof,1);same(q,b,before);d.chmod(0o700)
   ok('missing, non-directory, O_PATH and writable directory authority refused')
   for invalid in (H.expected([(9,9,9)],'summary')[-128:].hex(),'00'*128):
    run(exe,fd,q.name,invalid,9);same(q,b,before)
   ok('valid bundle but wrong expected proof refused')
   q.unlink()
   for i in range(len(b)):
    bad=b[:i]+bytes([b[i]^128])+b[i+1:];place(q,bad);before=q.stat();run(exe,fd,q.name,bad[-128:].hex(),9);same(q,bad,before)
    bad=b[:i];place(q,bad);before=q.stat();run(exe,fd,q.name,proof,9);same(q,bad,before)
   for bad in (b+b'x',b'x'*66321):
    place(q,bad);before=q.stat();run(exe,fd,q.name,proof,9);same(q,bad,before)
   ok('every truncated prefix and one-bit-per-byte corruption plus trailing and oversized data refused')
   place(q,b);before=q.stat()
   for name,n,off,val,trap,code in [('open',257,32,0xa0800,False,9),('read',0,32,66321,False,3),('file sync',74,16,0,False,8),('directory sync',74,16,4,False,8),('rewind',8,None,None,False,8),('file sync crash',74,16,0,True,-signal.SIGSYS),('directory sync crash',74,16,4,True,-signal.SIGSYS)]:
    run(exe,fd,q.name,proof,code,AI.reject(n,off,val,trap));same(q,b,before)
    run(exe,fd,q.name,proof);same(q,b,before);ok(name+' fault leaves exact inode, retry succeeds')
   for kind in ('replace','mutate','append','hardlink','directory mode'):
    place(q,b);before=q.stat()
    def mutate():
     if kind=='replace':q.rename(d/'original');place(q,b)
     elif kind=='mutate':place(q,bytes([b[0]^1])+b[1:])
     elif kind=='append':q.write_bytes(b+b'x')
     elif kind=='hardlink':os.link(q,d/'alias')
     else:d.chmod(0o770)
    traced(exe,fd,q.name,proof,mutate)
    if kind=='replace':assert (d/'original').read_bytes()==b and q.read_bytes()==b and q.stat().st_ino!=before.st_ino;(d/'original').unlink()
    elif kind=='mutate':assert q.read_bytes()==bytes([b[0]^1])+b[1:]
    elif kind=='append':assert q.read_bytes()==b+b'x'
    elif kind=='hardlink':assert q.stat().st_nlink==2;(d/'alias').unlink()
    else:d.chmod(0o700);assert q.read_bytes()==b
    ok('actual post-sync '+kind+' race rejected without repair or overwrite')
   q.unlink()
   # Recover a real R28-AI post-link uncertainty, not just fabricated fixture bytes.
   for mode in ('summary','profile'):
    p=a=None
    try:
     pub=ROOT/'r28ai/fixtures/bundle-publisher.elf';p,a=P.launch(pub,fd,mode,name=q.name,preexec=AI.reject(74,16,4))
     D.setup(a);E.action(a);D.wm(a);P.finish(p,8)
     actual=q.read_bytes();assert actual==H.expected([(0,0,0)],mode);before=q.stat()
     run(exe,fd,q.name,actual[-128:].hex());same(q,actual,before);q.unlink();ok(mode+' actual publisher uncertain link recovered')
    finally:P.cleanup(p,a)
  finally:os.close(fd)
 report.write_text('\n'.join(out)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
