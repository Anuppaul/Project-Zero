"""External signed-record integration, real descriptor checks and negative cases."""
import array,csv,errno,fcntl,gzip,hashlib,os,pathlib,random,socket,stat,subprocess as sp,sys,tempfile
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r23d'));from oracle import packet,check
PACK=packet();RAW=gzip.decompress((ROOT/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz').read_bytes())
INDEX=(ROOT/'r23kf/run/index.tsv').read_bytes();NATIVE=[R/'admit-index-native'];BASE=[sys.executable,R/'strict_chain.py']
def receive(a):
 fds=[]
 try:
  data,anc,flags,_=a.recvmsg(2048,socket.CMSG_SPACE(64),socket.MSG_CMSG_CLOEXEC)
  for l,t,b in anc:
   assert (l,t)==(socket.SOL_SOCKET,socket.SCM_RIGHTS);v=array.array('i');v.frombytes(b);fds.extend(v)
  assert flags&~socket.MSG_CMSG_CLOEXEC==0
  again,extra,ff,_=a.recvmsg(2048,socket.CMSG_SPACE(64),socket.MSG_CMSG_CLOEXEC)
  for l,t,b in extra:
   if (l,t)==(socket.SOL_SOCKET,socket.SCM_RIGHTS):v=array.array('i');v.frombytes(b);fds.extend(v)
  assert not again and not extra and ff&~socket.MSG_CMSG_CLOEXEC==0
  if data:
   assert len(anc)==len(fds)==1
   return data,fds.pop()
  assert not anc and not fds;return b'',None
 finally:
  for fd in fds:os.close(fd)
def run(data,head=NATIVE,env=None,cwd=None):
 a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
 with a,b,tempfile.TemporaryFile() as f:
  f.write(data);f.seek(0);p=sp.run(head,stdin=f,stdout=b,stderr=sp.PIPE,timeout=15,env=env,cwd=cwd);b.close()
  receipt,fd=receive(a)
  return p.returncode,p.stderr,receipt,fd
def success(result):
 rc,err,index,fd=result
 assert (rc,err,index)==(0,b'',INDEX) and fd is not None
 return fd
def authority(fd):
 s=os.fstat(fd)
 assert s.st_mode==stat.S_IFREG|0o400 and s.st_nlink==0 and s.st_size==len(RAW)
 assert fcntl.fcntl(fd,1034)==63 and not os.get_inheritable(fd)
 assert os.lseek(fd,0,os.SEEK_CUR)==0 and os.pread(fd,len(RAW)+1,0)==RAW
 for op in (lambda:os.pwrite(fd,b'X',0),lambda:os.ftruncate(fd,len(RAW)-1),lambda:os.ftruncate(fd,len(RAW)+1),lambda:fcntl.fcntl(fd,1033,0x1)):
  try:op()
  except OSError as e:assert e.errno==errno.EPERM
  else:raise AssertionError('sealed mutation permitted')
 import mmap
 try:m=mmap.mmap(fd,len(RAW),flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE)
 except OSError as e:assert e.errno==errno.EPERM
 else:m.close();raise AssertionError('writable shared mmap permitted')
 try:os.fchmod(fd,0o500)
 except OSError as e:assert e.errno==errno.EPERM
 else:raise AssertionError('executable permission allowed')
 assert os.pread(fd,len(RAW)+1,0)==RAW
def refusal(result):
 rc,err,receipt,fd=result
 if fd is not None:os.close(fd)
 assert (rc,err,receipt,fd)==(1,b'',b'',None),(rc,err,receipt,fd)
def flip(data,i,bit):
 return data[:i]+bytes([data[i]^(1<<bit)])+data[i+1:]
def main(out,seed):
 rows=[];rng=random.Random(seed)
 def case(label,data,valid=False,baseline=False):
  assert check(data)==valid,label
  res=run(data)
  if valid:
   fd=success(res)
   try:authority(fd)
   finally:os.close(fd)
  else:refusal(res)
  rows.append((label,'native','accept' if valid else 'reject'))
  if baseline:
   res=run(data,BASE)
   if valid:
    fd=success(res)
    try:authority(fd)
    finally:os.close(fd)
   else:refusal(res)
   rows.append((label,'external','accept' if valid else 'reject'))
 for i in range(5):case('valid '+str(i),PACK,True,True)
 for i in range(256):
  for bit in range(8):case(f'envelope bit {i}/{bit}',flip(PACK,i,bit),baseline=(i%32==0 and bit==0))
 for i in range(600):
  at=rng.randrange(256,len(PACK));bit=rng.randrange(8);case(f'payload bit {at}/{bit}',flip(PACK,at,bit),baseline=(i%100==0))
 for i in (0,1,8,47,48,191,192,255,256,10371,10372,51383,51384,56260,56261,len(PACK)-1):
  case('truncate '+str(i),PACK[:i],baseline=True)
 for ext in (b'\0',b'x',b'\0'*4096,PACK):case('surplus '+str(len(ext)),PACK+ext,baseline=True)
 for i in range(20):
  b=bytearray(PACK)
  for _ in range(4):
   pos=rng.randrange(len(b));b[pos]^=1<<rng.randrange(8)
  case('mutations '+str(i),bytes(b))
 with tempfile.TemporaryDirectory() as d:
  # No path reopen; fake binaries in cwd and hostile loader env are ignored by sealed exec + empty env.
  root=pathlib.Path(d);(root/'admit-release').write_bytes(b'evil');(root/'consume-release').write_bytes(b'evil')
  before={x.name:x.read_bytes() for x in root.iterdir()}
  fd=success(run(PACK,env={'PATH':d,'LD_PRELOAD':'/does-not-exist.so','LD_LIBRARY_PATH':d},cwd=d))
  # Outer static binary ignores LD_PRELOAD; exact data from sealed internal components.
  try:authority(fd)
  finally:os.close(fd)
  assert {x.name:x.read_bytes() for x in root.iterdir()}==before
  rows.append(('fake cwd tools and loader env, no writes','native','accept'))
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('case','implementation','outcome'));w.writerows(rows)
 print(len(rows),'integration cases passed;',sum(r[1]=='native' for r in rows),'native;',sum(r[1]=='external' for r in rows),'external')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
