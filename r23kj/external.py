"""External healthy-path benchmark baseline; not delivered runtime or recovery tool."""
import fcntl,json,os,pathlib,struct,subprocess as sp,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
def main():
 assert len(sys.argv)==3 and sys.argv[1]=='install'
 expected=int(sys.argv[2]);p=pathlib.Path('/proc/self/fd/3').resolve()
 def kd(*args):
  return sp.check_output([ROOT/'r23kd/lifecycle-native',p,*args],env={})
 old=json.loads(kd('status'));assert old['generation']==expected
 j=p/'.pz-kj-install';j.mkdir(mode=0o700)
 fd=os.open(j,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 parent=os.open(p,os.O_RDONLY|os.O_DIRECTORY);nonce=os.urandom(16)
 ps=os.fstat(parent);js=os.fstat(fd)
 def record(name,b):
  f=os.open(j/name,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
  assert os.write(f,b)==len(b);os.fsync(f);os.close(f);os.fsync(fd)
 record('.pz-kj-intent',struct.pack('<8sQQQQ16sQ',b'PZKJ001\0',ps.st_dev,ps.st_ino,js.st_dev,js.st_ino,nonce,expected));os.fsync(parent)
 name=sp.check_output([ROOT/'r23ki/sync-stage-native','create'],pass_fds=(3,),env={})
 record('.pz-kj-staged',name);assert os.write(1,b'STAGED '+name)==50
 state=kd('activate',str(expected),name.strip().decode());s=json.loads(state)
 assert s=={'current':name.strip().decode(),'generation':expected+1,'previous':old['current']}
 dest=p/('.pz-kj-done-'+nonce.hex());assert not dest.exists();j.rename(dest);os.fsync(parent)
 assert os.write(1,b'ACTIVE '+state)==7+len(state)
if __name__=='__main__':main()
