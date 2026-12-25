"""External matched sync/recovery baseline using the same pinned KH stage binary."""
import ctypes,fcntl,hashlib,os,pathlib,re,stat,struct,subprocess as sp,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
WORK='.pz-ki-work';MARK='.pz-ki-owner';NAME=re.compile(rb'\.pz-stage-[0-9a-f]{32}\n\Z')
DF=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
FF=os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC
KH=ROOT/'r23kh/stage-native'
DIRS=['','profile','tools','profile/bin','profile/data','profile/lib','profile/licenses','profile/reference','profile/tools']
LIB=ctypes.CDLL(None,use_errno=True)
class Refusal(Exception):pass
def require(c):
 if not c:raise Refusal
def ren(oldfd,old,newfd,new):
 if LIB.renameat2(oldfd,os.fsencode(old),newfd,os.fsencode(new),1):
  e=ctypes.get_errno();raise OSError(e,os.strerror(e))
def directory(fd):
 s=os.fstat(fd);require(s.st_mode==stat.S_IFDIR|0o700 and s.st_uid==os.geteuid());return s
def same(fd,parent,name):
 a=os.fstat(fd);b=os.stat(name,dir_fd=parent,follow_symlinks=False)
 require((a.st_dev,a.st_ino,a.st_mode,a.st_uid)==(b.st_dev,b.st_ino,b.st_mode,b.st_uid))
def prefix(p,w):
 a=directory(p);b=directory(w);return struct.pack('<8sQQQQ',b'PZKI001\0',a.st_dev,a.st_ino,b.st_dev,b.st_ino)
def main():
 fds=[]
 def fd(x):fds.append(x);return x
 try:
  require(len(sys.argv)==2 and sys.argv[1] in ('create','recover'))
  p=fd(os.open('.',DF,dir_fd=3));directory(p);fcntl.flock(p,fcntl.LOCK_EX|fcntl.LOCK_NB);os.umask(0o077)
  if sys.argv[1]=='recover':
   try:w=fd(os.open(WORK,DF,dir_fd=p))
   except FileNotFoundError:print('clean');return 0
   expect=prefix(p,w);m=fd(os.open(MARK,FF,dir_fd=w));s=os.fstat(m)
   require(s.st_mode==stat.S_IFREG|0o600 and s.st_uid==os.geteuid() and s.st_nlink==1 and s.st_size==64)
   b=os.pread(m,65,0);require(len(b)==64 and b[:40]==expect and b[56:]==b'\0'*8)
   same(w,p,WORK);same(m,w,MARK);q='.pz-ki-quarantine-'+b[40:56].hex();ren(p,WORK,p,q);os.fsync(p);print(q);return 0
  os.mkdir(WORK,0o700,dir_fd=p);w=fd(os.open(WORK,DF,dir_fd=p));b=prefix(p,w)+os.urandom(16)+b'\0'*8
  m=fd(os.open(MARK,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=w));require(os.write(m,b)==64)
  for f in (m,w,p):os.fsync(f)
  code=KH.read_bytes();require(len(code)==46509 and hashlib.sha256(code).hexdigest()=='3da1a8b268a19fc617f9772aca9569c96c36da6a5c35eeb8ca16d7deac218d45')
  ex=fd(os.memfd_create('pz-ki-external-kh',0x13));require(os.write(ex,code)==len(code));os.fchmod(ex,0o500);fcntl.fcntl(ex,1033,63);require(fcntl.fcntl(ex,1034)==63)
  q=sp.run(['stage-native'],executable=f'/proc/self/fd/{ex}',stdin=0,capture_output=True,env={},preexec_fn=lambda:os.dup2(w,3,inheritable=True),pass_fds=tuple({3,w,ex}),timeout=30)
  require(q.returncode==0 and not q.stderr and NAME.fullmatch(q.stdout))
  name=q.stdout.strip().decode();root=fd(os.open(name,DF,dir_fd=w));directory(root);dirs={'':root}
  for d in DIRS[1:]:
   par,_,base=d.rpartition('/');dirs[d]=fd(os.open(base,DF,dir_fd=dirs[par]));directory(dirs[d])
  index=(ROOT/'r23kf/run/index.tsv').read_bytes();require(hashlib.sha256(index).hexdigest()=='7c8764e7e81a32db5b50f307e78013e2b853a702e40d58dbb3d1d8d0c67bb06f')
  files=[]
  for row in index.decode().splitlines()[1:]:
   path,off,n,mode=row.split('\t');files.append(('profile/'+path,int(n),int(mode,8)))
  files.extend([('tools/verify-profile',4877,0o755),('tools/launch-static',3065,0o755)])
  for path,n,mode in files:
   par,_,base=path.rpartition('/');f=os.open(base,FF,dir_fd=dirs[par])
   try:
    s=os.fstat(f);require(s.st_mode==stat.S_IFREG|mode and s.st_uid==os.geteuid() and s.st_nlink==1 and s.st_size==n);os.fsync(f)
   finally:os.close(f)
  for d in reversed(DIRS):os.fsync(dirs[d])
  os.fsync(w);same(root,w,name);ren(w,name,p,name);same(root,p,name);os.fsync(w);os.fsync(p)
  same(w,p,WORK);ret='.pz-ki-retired-'+b[40:56].hex();ren(p,WORK,p,ret);os.fsync(p)
  same(w,p,ret);same(m,w,MARK);os.unlink(MARK,dir_fd=w);os.fsync(w);os.rmdir(ret,dir_fd=p);os.fsync(p)
  print(name);return 0
 except (OSError,ValueError,Refusal,sp.SubprocessError):return 1
 finally:
  for x in fds:os.close(x)
if __name__=='__main__':sys.exit(main())
