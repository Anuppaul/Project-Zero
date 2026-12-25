"""External matched orchestration baseline using the same exact native children."""
import array,fcntl,hashlib,os,pathlib,socket,stat,subprocess as sp,sys,time
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
# Independent explicit pins (not imported from native byte layout).
PINS=[
 ('r23e/admit-release',4272,'f91cd2b92d0b6cf1ba376b3bf81535c6724db70ff75d491f67c437371fbf8c19'),
 ('r23e/consume-release',4272,'6bf872c58fd62894abcdc21662231bbf509c3cb5b6a3d3ffa20c3cf631261f34'),
 ('r23ke/gunzip-native',3533,'973176f6f8220c64ee235e7bc2798eaaa2c3ddac255a5d0a703ab49a54c28069'),
 ('r23kf/ustar-native',12099,'bc297da865bae92bbe766f8331ed294e69354df4bc1f62e95a9bc0cd6845ed5c')]
class Refusal(Exception):pass
def require(x):
 if not x:raise Refusal
def metadata(fd,n):
 s=os.fstat(fd);require(s.st_mode==stat.S_IFREG|0o400 and s.st_size==n and s.st_nlink==0 and fcntl.fcntl(fd,1034)==63)
def seal(fd,n):
 os.fchmod(fd,0o400);fcntl.fcntl(fd,1033,63);metadata(fd,n);os.lseek(fd,0,0)
def allwrite(fd,b):
 while b:
  n=os.write(fd,b);require(n>0);b=b[n:]
def receive(s,n):
 fds=[]
 try:
  m,anc,flags,_=s.recvmsg(n+1,socket.CMSG_SPACE(16*4),socket.MSG_CMSG_CLOEXEC|socket.MSG_DONTWAIT)
  for l,t,b in anc:
   require((l,t)==(socket.SOL_SOCKET,socket.SCM_RIGHTS));v=array.array('i');v.frombytes(b);fds.extend(v)
  require(len(m)==n and len(anc)==1 and len(fds)==1 and flags&~socket.MSG_CMSG_CLOEXEC==0 and not os.get_inheritable(fds[0]))
  e,anc,flags,_=s.recvmsg(2,socket.CMSG_SPACE(16*4),socket.MSG_CMSG_CLOEXEC|socket.MSG_DONTWAIT)
  for l,t,b in anc:
   if (l,t)==(socket.SOL_SOCKET,socket.SCM_RIGHTS):
    v=array.array('i');v.frombytes(b);fds.extend(v)
  require(not e and not anc and flags&~socket.MSG_CMSG_CLOEXEC==0)
  return m,fds.pop()
 finally:
  for fd in fds:os.close(fd)
def main():
 end=time.monotonic()+10;fds=[]
 def track(fd):fds.append(fd);return fd
 def child(i,inp,out,args=()):
  path,n,digest=PINS[i];b=(ROOT/path).read_bytes()
  require(len(b)==n and hashlib.sha256(b).hexdigest()==digest)
  fd=track(os.memfd_create('pz-external-code',0x13));allwrite(fd,b);os.fchmod(fd,0o500);fcntl.fcntl(fd,1033,63)
  require(fcntl.fcntl(fd,1034)==63)
  p=sp.Popen(['pz-component',*args],executable=f'/proc/self/fd/{fd}',stdin=inp,stdout=out,env={},pass_fds=(fd,))
  try:require(p.wait(timeout=max(0,end-time.monotonic()))==0)
  except sp.TimeoutExpired:p.kill();p.wait();raise Refusal
 def data():return track(os.memfd_create('pz-external-data',0x0b))
 try:
  with socket.socket(fileno=1) as output:
   require(output.family==socket.AF_UNIX and output.type==socket.SOCK_SEQPACKET)
   a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
   with a,b:
    child(0,0,b);b.close();m,snap=receive(a,1);track(snap);require(m==b'Z');metadata(snap,59326);os.lseek(snap,0,0)
   gz=data();child(1,snap,gz,('1',));seal(gz,41012)
   tar=data();child(2,gz,tar);seal(tar,194560)
   idx=data();child(3,tar,idx);seal(idx,1040);os.lseek(tar,0,0)
   index=os.pread(idx,1041,0)
   require(len(index)==1040 and hashlib.sha256(index).hexdigest()=='7c8764e7e81a32db5b50f307e78013e2b853a702e40d58dbb3d1d8d0c67bb06f')
   require(time.monotonic()<end)
   require(output.sendmsg([index],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[tar]))],socket.MSG_NOSIGNAL|socket.MSG_DONTWAIT)==1040)
  return 0
 except (OSError,ValueError,Refusal,sp.SubprocessError):return 1
 finally:
  for fd in fds:os.close(fd)
if __name__=='__main__':sys.exit(main())
