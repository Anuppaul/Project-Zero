"""External native independent recovery state classification oracle."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,tempfile,stat,subprocess as sp,importlib.util,json,signal,resource,ctypes as C,socket,array,fcntl,struct,select
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('journal_oracle',ROOT/'r28ak/test.py')
AK=importlib.util.module_from_spec(spec);spec.loader.exec_module(AK)
AJ,AI,H,P=AK.AJ,AK.AI,AK.H,AK.P
def classify(exe,bfd,afd,name='bundle',want=(1,1,1),code=0,**kw):
 p,a=AK.spawn(exe,[name],bfd,afd,**kw)
 try:
  out,err=p.communicate(timeout=6);assert p.returncode==code and not err,(p.returncode,code,out,err)
  if code==0:
   expected=json.dumps(dict(zip(('journal','bundle','pair'),want)),separators=(',',':')).encode()+b'\n'
   assert out==expected,(out,expected)
  else:assert not out,out
  assert a.recv(1)==b''
 finally:P.cleanup(p,a)
def names(exe,bfd,afd,want=(),code=0,**kw):
 p,a=AK.spawn(exe,[],bfd,afd,**kw)
 try:
  out,err=p.communicate(timeout=8);assert p.returncode==code and not err,(p.returncode,code,out,err)
  expected=b''.join(x.encode()+b'\n' for x in sorted(set(want))) if code==0 else b''
  assert out==expected,(out[:300],expected[:300]);assert a.recv(1)==b''
 finally:P.cleanup(p,a)
def traced(exe,bfd,afd,name,mutate,nr,count,want):
 # Real kernel seccomp user notification stops the target syscall before
 # execution, permitting a deterministic external race without ptrace.
 c=C.CDLL(None,use_errno=True)
 F,G=H.AG.AF.AD.Filter,H.AG.AF.AD.Prog
 filters=(F*4)(F(0x20,0,0,0),F(0x15,0,1,nr),F(6,0,0,0x7fc00000),F(6,0,0,0x7fff0000))
 pr=G(4,filters);a,b=socket.socketpair();a.settimeout(5)
 src4=fcntl.fcntl(bfd,fcntl.F_DUPFD_CLOEXEC,20);src5=fcntl.fcntl(afd,fcntl.F_DUPFD_CLOEXEC,20)
 rd,wr=os.pipe();pid=os.fork()
 if pid==0:
  try:
   a.close();os.close(rd)
   if c.prctl(38,1,0,0,0):os._exit(111)
   listener=c.syscall(317,1,8,C.byref(pr))
   if listener<0:os._exit(112)
   b.sendmsg([b'L'],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[listener]))]);os.close(listener);b.close()
   os.dup2(wr,1);os.dup2(src4,4);os.dup2(src5,5);os.close(src4);os.close(src5)
   os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name,name],{})
  except BaseException:os._exit(113)
 listener=None;b.close();os.close(src4);os.close(src5);os.close(wr)
 try:
  msg,anc,_,_=a.recvmsg(1,socket.CMSG_SPACE(4));assert msg==b'L'
  for level,typ,data in anc:
   if level==socket.SOL_SOCKET and typ==socket.SCM_RIGHTS:listener=struct.unpack('i',data[:4])[0]
  assert listener is not None
  for i in range(count):
   assert select.select([listener],[],[],5)[0]
   req=bytearray(80);fcntl.ioctl(listener,0xc0502100,req,True)
   id,tid,flags,got,arch,ip,arg=struct.unpack_from('<QIIiIQQ',req)
   assert got==nr,(got,nr)
   if i==count-1:mutate()
   fcntl.ioctl(listener,0xc0182101,struct.pack('<QqiI',id,0,0,1))
  _,st=os.waitpid(pid,0);assert os.WIFEXITED(st) and os.WEXITSTATUS(st)==0,st
  actual=os.read(rd,1024);assert actual==json.dumps(dict(zip(('journal','bundle','pair'),want)),separators=(',',':')).encode()+b'\n',actual
 finally:
  a.close();os.close(rd)
  if listener is not None:os.close(listener)
  try:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
  except ProcessLookupError:pass
def regular_output(exe,args,bfd,afd,path):
 AJ.place(path,b'sentinel');before=path.stat()
 out=os.open(path,os.O_WRONLY|os.O_APPEND);sources=[fcntl.fcntl(v,fcntl.F_DUPFD_CLOEXEC,20) for v in (out,bfd,afd)];os.close(out)
 pid=os.fork()
 if pid==0:
  try:
   for src,dest in zip(sources,(1,4,5)):os.dup2(src,dest)
   for src in sources:os.close(src)
   os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name,*args],{})
  except BaseException:os._exit(111)
 for src in sources:os.close(src)
 _,status=os.waitpid(pid,0);assert os.WIFEXITED(status) and os.WEXITSTATUS(status)==1
 AJ.same(path,b'sentinel',before);path.unlink()
def main(exe,scan,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=[]
 def ok(n):out.append(n);print(n,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);q=d/'bundle';r=a/'bundle';b=H.expected([(1,0,0)],'summary');proof=AK.record(d,q.name,b)
  try:
   classify(exe,bfd,afd,want=(0,0,0));names(scan,bfd,afd);ok('both absent and empty inventory')
   for mode in ('summary','profile'):
    for rows in ([],[(1,0,0)],[(123456,234567,345678)]*3120):
     raw=H.expected(rows,mode);pr=AK.record(d,q.name,raw);AJ.place(q,raw);AJ.place(r,pr)
     bs=q.stat();rs=r.stat();classify(exe,bfd,afd);AJ.same(q,raw,bs);AJ.same(r,pr,rs)
     ok(mode+' '+str(len(rows))+' row exact valid pair')
   AJ.place(r,proof);q.unlink();classify(exe,bfd,afd,want=(1,0,0));ok('journal only structurally valid, no bundle proof assertion')
   AJ.place(q,b);r.unlink();classify(exe,bfd,afd,want=(0,1,0));ok('bundle only content consistent, no authority assertion')
   AJ.place(r,proof);AJ.place(q,H.expected([(9,0,0)],'summary'));classify(exe,bfd,afd,want=(1,1,2));ok('independently valid substituted bundle mismatched')
   for jstate in (0,1,2):
    for bstate in (0,1,2):
     for p in (q,r):
      if p.exists():p.unlink()
     if jstate:AJ.place(r,proof if jstate==1 else b'corrupt')
     if bstate:AJ.place(q,b if bstate==1 else b'corrupt')
     classify(exe,bfd,afd,want=(jstate,bstate,int(jstate==bstate==1)))
   ok('complete 3x3 absent/valid/invalid state matrix')
   for p in (q,r):
    if p.exists():p.unlink()
   for target,good_other in ((q,r),(r,q)):
    AJ.place(good_other,proof if good_other==r else b)
    for kind in ('symlink','directory','fifo','hardlink','wrong mode'):
     if kind=='symlink':target.symlink_to('absent')
     elif kind=='directory':target.mkdir()
     elif kind=='fifo':os.mkfifo(target)
     else:
      AJ.place(target,b if target==q else proof)
      if kind=='hardlink':os.link(target,target.with_name('alias'))
      else:target.chmod(0o644)
     st=target.lstat();classify(exe,bfd,afd,want=(1,2,0) if target==q else (2,1,0))
     st2=target.lstat();assert (st.st_ino,st.st_mode,st.st_nlink)==(st2.st_ino,st2.st_mode,st2.st_nlink)
     if kind=='directory':target.rmdir()
     else:target.unlink()
     if kind=='hardlink':target.with_name('alias').unlink()
     ok(('bundle ' if target==q else 'journal ')+kind+' independently unadmitted')
    good_other.unlink()
   AJ.place(q,b);AJ.place(r,proof)
   for i in range(len(proof)):
    m=proof[:i]+bytes([proof[i]^128])+proof[i+1:];AJ.place(r,m)
    # Digest fields in structurally intact standalone proof are not authenticated.
    classify(exe,bfd,afd,want=(2,1,0) if i<136 else (1,1,2))
   AJ.place(r,proof);ok('all journal bytes mutated: structural invalidity vs valid-header proof mismatch')
   for i in range(len(b)):
    m=b[:i]+bytes([b[i]^128])+b[i+1:];AJ.place(q,m);classify(exe,bfd,afd,want=(1,2,0))
   AJ.place(q,b);ok('every bundle byte independently corrupted and refused')
   for case,n,off,val,want in [('journal pread',17,32,233,(3,1,3)),('bundle read',0,32,66321,(1,3,3)),('bundle rewind',8,None,None,(1,3,3)),('nofollow open',257,32,0xa0800,(3,3,3))]:
    classify(exe,bfd,afd,want=want,preexec=AI.reject(n,off,val));ok(case+' fault indeterminate not absent')
   classify(exe,bfd,afd,preexec=AI.reject(74));ok('all filesystem sync denied: classification remains read only')
   traced(exe,bfd,afd,q.name,lambda:AJ.place(q,b[:-1]+bytes([b[-1]^1])),8,1,(1,3,3));AJ.place(q,b);ok('actual bundle mutation at reread boundary indeterminate')
   traced(exe,bfd,afd,q.name,lambda:AJ.place(r,proof[:-1]+bytes([proof[-1]^1])),17,3,(3,1,3));AJ.place(r,proof);ok('actual journal mutation at final read boundary indeterminate')
   for bad in ('','../x','/x','.hidden','a/b','x'*65):
    classify(exe,bfd,afd,bad,code=1)
   classify(exe,bfd,bfd,code=1);classify(exe,bfd,None,code=1);names(scan,bfd,bfd,code=1);names(scan,bfd,None,code=1);ok('invalid arguments and directory authority fail closed')
   regular_output(exe,['bundle'],bfd,afd,Path(t)/'stdout');regular_output(scan,[],bfd,afd,Path(t)/'stdout');ok('regular stdout refused without changing sentinel')
   q.unlink();r.unlink()
   for n in ('z','a','a-1','a.1','B','0','A'*64):AJ.place(d/n,b'')
   for n in ('z','c','Z','A'*64):AJ.place(a/n,b'')
   want=[x.name for x in d.iterdir()]+[x.name for x in a.iterdir()]
   off=(os.lseek(bfd,0,os.SEEK_CUR),os.lseek(afd,0,os.SEEK_CUR));names(scan,bfd,afd,want)
   assert off==(os.lseek(bfd,0,os.SEEK_CUR),os.lseek(afd,0,os.SEEK_CUR));ok('sorted canonical union, dedup and borrowed directory offsets unchanged')
   for bad in ('.hidden','a b','é','a'*65):
    p=d/bad;AJ.place(p,b'');names(scan,bfd,afd,code=9);p.unlink()
   ok('unsupported names fail closed with no partial inventory')
   for p in list(d.iterdir())+list(a.iterdir()):p.unlink()
   want=[f'n{i:03d}' for i in range(256)]
   for i,n in enumerate(want):AJ.place((d if i%2 else a)/n,b'')
   names(scan,bfd,afd,want);AJ.place(d/'overflow',b'');names(scan,bfd,afd,code=2);(d/'overflow').unlink()
   ok('256-name cap succeeds, 257th refuses without prefix')
   names(scan,bfd,afd,code=3,preexec=AI.reject(217));ok('getdents denial no inventory output')
  finally:os.close(bfd);os.close(afd)
 report.write_text('\n'.join(out)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
