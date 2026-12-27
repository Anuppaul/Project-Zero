"""External oracle for native unified inventory and observed stability."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,tempfile,stat,subprocess as sp,importlib.util,json,signal,resource,socket,array,fcntl,ctypes as C,struct,select,time
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('inventory_oracle',ROOT/'r28al/test.py')
AL=importlib.util.module_from_spec(spec);spec.loader.exec_module(AL)
AK,AJ,AI,H,P=AL.AK,AL.AJ,AL.AI,AL.H,AL.P
def expected(entries):
 return json.dumps({'snapshot':'observed-stable','entries':[dict(name=n,journal=j,bundle=b,pair=p) for n,(j,b,p) in sorted(entries.items())]},separators=(',',':')).encode()+b'\n'
def run(exe,bfd,afd,entries=None,code=0,**kw):
 p,a=AK.spawn(exe,[],bfd,afd,**kw)
 try:
  out,err=p.communicate(timeout=45);assert p.returncode==code and not err,(p.returncode,code,out[:500],err)
  assert out==(expected(entries) if code==0 else b''),(out[:500],expected(entries)[:500] if entries is not None else b'')
  assert a.recv(1)==b''
 finally:P.cleanup(p,a)
def raced(exe,bfd,afd,trigger,mutate):
 # Real seccomp notification pauses scanner getdents across descendant exec.
 # Small fixture gives exactly two getdents calls per directory per scan.
 c=C.CDLL(None,use_errno=True);F,G=H.AG.AF.AD.Filter,H.AG.AF.AD.Prog
 filt=(F*4)(F(0x20,0,0,0),F(0x15,0,1,217),F(6,0,0,0x7fc00000),F(6,0,0,0x7fff0000))
 pr=G(4,filt);a,b=socket.socketpair();a.settimeout(5)
 src4=fcntl.fcntl(bfd,fcntl.F_DUPFD_CLOEXEC,20);src5=fcntl.fcntl(afd,fcntl.F_DUPFD_CLOEXEC,20);rd,wr=os.pipe();pid=os.fork()
 if pid==0:
  try:
   a.close();os.close(rd)
   if c.prctl(38,1,0,0,0):os._exit(111)
   listener=c.syscall(317,1,8,C.byref(pr))
   if listener<0:os._exit(112)
   b.sendmsg([b'L'],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[listener]))]);os.close(listener);b.close()
   os.dup2(wr,1);os.dup2(src4,4);os.dup2(src5,5);os.close(src4);os.close(src5)
   os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name],{})
  except BaseException:os._exit(113)
 listener=None;b.close();os.close(wr);os.close(src4);os.close(src5);count=0;reaped=False
 try:
  msg,anc,_,_=a.recvmsg(1,socket.CMSG_SPACE(4));assert msg==b'L'
  for level,typ,data in anc:
   if level==socket.SOL_SOCKET and typ==socket.SCM_RIGHTS:listener=struct.unpack('i',data[:4])[0]
  assert listener is not None
  deadline=time.monotonic()+15
  while time.monotonic()<deadline:
   wp,st=os.waitpid(pid,os.WNOHANG)
   if wp:
    reaped=True;assert os.WIFEXITED(st) and os.WEXITSTATUS(st)==8,(st,count)
    assert count>=trigger and os.read(rd,1024)==b'';return
   if not select.select([listener],[],[],.05)[0]:continue
   req=bytearray(80)
   try:fcntl.ioctl(listener,0xc0502100,req,True)
   except FileNotFoundError:continue
   id,tid,flags,nr,arch,ip,arg=struct.unpack_from('<QIIiIQQ',req);assert nr==217;count+=1
   if count==trigger:mutate()
   fcntl.ioctl(listener,0xc0182101,struct.pack('<QqiI',id,0,0,1))
  raise AssertionError('race timeout')
 finally:
  a.close();os.close(rd)
  if listener is not None:os.close(listener)
  if not reaped:
   try:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
   except ProcessLookupError:pass
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=[]
 def ok(n):out.append(n);print(n,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t)
  try:
   run(exe,bfd,afd,{});ok('empty four scans two passes and final metadata sweep')
   entries={}
   for mode in ('summary','profile'):
    for kind,rows in [('empty',[]),('mixed',[(1,0,0),(1,10001,1),(0,0,0)]),('max',[(123456,234567,345678)]*3120)]:
     n=mode+'-'+kind;b=H.expected(rows,mode);AJ.place(d/n,b);AJ.place(a/n,AK.record(d,n,b));entries[n]=(1,1,1)
   run(exe,bfd,afd,entries);ok('both selectors empty/mixed/3120 rows in one report')
   b=H.expected([(1,0,0)],'summary')
   AJ.place(d/'bundle-only',b);entries['bundle-only']=(0,1,0)
   AJ.place(a/'journal-only',AK.record(d,'journal-only',b));entries['journal-only']=(1,0,0)
   AJ.place(d/'mismatch',H.expected([(9,0,0)],'summary'));AJ.place(a/'mismatch',AK.record(d,'mismatch',b));entries['mismatch']=(1,1,2)
   AJ.place(d/'invalid',b'bad');AJ.place(a/'invalid',b'bad');entries['invalid']=(2,2,0)
   (d/'symlink').symlink_to('absent');entries['symlink']=(0,2,0)
   os.mkfifo(a/'fifo',0o600);entries['fifo']=(2,0,0)
   n='Z'*64;AJ.place(d/n,b);entries[n]=(0,1,0)
   before={str(p):p.lstat() for p in list(d.iterdir())+list(a.iterdir())}
   off=(os.lseek(bfd,0,os.SEEK_CUR),os.lseek(afd,0,os.SEEK_CUR));run(exe,bfd,afd,entries);run(exe,bfd,afd,entries)
   assert off==(os.lseek(bfd,0,os.SEEK_CUR),os.lseek(afd,0,os.SEEK_CUR))
   for name,st in before.items():
    after=Path(name).lstat();assert (st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(after.st_ino,after.st_mode,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
   ok('mixed independent states sorted exact repeat, metadata and borrowed offsets unchanged')
   run(exe,bfd,afd,entries,preexec=AI.reject(74));ok('all fsync denied: read-only report unaffected')
   run(exe,bfd,bfd,code=1);run(exe,bfd,None,code=1);AL.regular_output(exe,[],bfd,afd,Path(t)/'stdout');ok('invalid authorities and regular stdout refusal')
   for nr,off,val in [(319,None,None),(72,24,1033),(57,None,None),(322,None,None),(217,None,None)]:
    run(exe,bfd,afd,code=3,preexec=AI.reject(nr,off,val))
   ok('memfd/sealing/fork/execveat/getdents faults no report')
   run(exe,bfd,afd,code=8,preexec=AI.reject(17,32,233));ok('indeterminate child classification suppresses report')
   (d/'.hidden').touch();run(exe,bfd,afd,code=9);(d/'.hidden').unlink();ok('unsupported inventory name no report')
   for p in list(d.iterdir())+list(a.iterdir()):p.unlink()
   # Maximum report size uses maximum canonical name length.
   entries={}
   for i in range(256):
    n=f'{i:03d}'+'x'*61;AJ.place((d if i%2 else a)/n,b'bad');entries[n]=(0,2,0) if i%2 else (2,0,0)
   run(exe,bfd,afd,entries);AJ.place(d/'overflow',b'');run(exe,bfd,afd,code=2);(d/'overflow').unlink();ok('256 maximal names report; 257th cap no report')
   for p in list(d.iterdir())+list(a.iterdir()):p.unlink()
   for kind in ('add during second scan','unsupported name during second scan','remove during second scan','replace matched pair same codes','replace during third scan','change during final scan'):
    q=d/'bundle';r=a/'bundle';AJ.place(q,b);AJ.place(r,AK.record(d,q.name,b))
    def mutate():
     if kind in ('add during second scan','change during final scan'):AJ.place(d/'new',b)
     elif kind=='unsupported name during second scan':AJ.place(d/'.hidden',b)
     elif kind=='remove during second scan':q.unlink()
     else:
      new=H.expected([(9,0,0)],'summary');AJ.place(q,new);AJ.place(r,AK.record(d,q.name,new))
    raced(exe,bfd,afd,13 if kind=='change during final scan' else 9 if kind=='replace during third scan' else 5,mutate)
    for p in list(d.iterdir())+list(a.iterdir()):p.unlink()
    ok('actual '+kind+' detected uncertainty without output')
  finally:os.close(bfd);os.close(afd)
 report.write_text('\n'.join(out)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
