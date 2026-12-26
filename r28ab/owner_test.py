"""Test external collector descriptor bridge with actual native publisher, synthetic X11 peer."""
import fcntl,os,pathlib,socket,subprocess as sp,sys,tempfile
import owner_desktop as od
from audit import ROOT
sys.path.insert(0,str(ROOT/'r28y'))
from supervisor_test import D,E,summary,profile,jsonline
R=pathlib.Path(__file__).resolve().parent
def child(s,d,mode,invalid):
 # Keep incoming descriptors above destinations before deliberately occupying 3/4.
 s=fcntl.fcntl(s,fcntl.F_DUPFD_CLOEXEC,20);d=fcntl.fcntl(d,fcntl.F_DUPFD_CLOEXEC,20)
 for i,p in ((3,'/dev/null'),(4,'/dev/zero')):
  f=os.open(p,os.O_RDONLY)
  if f!=i:os.dup2(f,i,inheritable=(i==3));os.close(f)
  else:os.set_inheritable(i,i==3)
 before=[(os.fstat(i),os.get_inheritable(i)) for i in (3,4)]
 with socket.socket(fileno=s) as sock:
  try:
   od.native_launch(sock,d,mode,b'x' if invalid else b'')
   assert not invalid,'invalid cookie accepted'
  except ValueError:
   assert invalid,'unexpected native failure'
  assert before==[(os.fstat(i),os.get_inheritable(i)) for i in (3,4)]
 os.close(d)
def main(out):
 rows=[]
 for mode,invalid in [('summary',False),('profile',False),('summary',True)]:
  with tempfile.TemporaryDirectory() as t:
   a,b=socket.socketpair();a.settimeout(10);fd=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
   p=sp.Popen([sys.executable,'-B',__file__,'child',str(b.fileno()),str(fd),mode,str(int(invalid))],pass_fds=(b.fileno(),fd),stdout=sp.PIPE,stderr=sp.PIPE)
   b.close();os.close(fd)
   try:
    if not invalid:
     D.setup(a);E.action(a,435,94,b'Export writes');E.action(a);E.action(a,435,154,b'Export writes');E.action(a);E.action(a,80,302,b'Export writes');E.action(a);D.wm(a)
    stdout,stderr=p.communicate(timeout=20);assert (p.returncode,stdout,stderr)==(0,b'',b''),(p.returncode,stdout,stderr)
    files=list(pathlib.Path(t).iterdir())
    if invalid:assert not files
    else:
     assert len(files)==1 and files[0].name==mode+'.receipt'
     res=sp.run([od.INSPECTOR],input=files[0].read_bytes(),capture_output=True,timeout=5)
     v=[(1,0,0),(1,1,0),(0,0,0)]
     assert (res.returncode,res.stdout,res.stderr)==(0,jsonline(summary(v) if mode=='summary' else profile(v)),b'')
    rows.append('actual native collector descriptor bridge '+mode+(' bad-cookie refusal' if invalid else ' exact receipt')+'; original fd3/4 restored')
   finally:
    if p.poll() is None:p.kill();p.wait()
    a.close()
 (out/'owner-tests.txt').write_text('\n'.join(rows)+'\n');print('\n'.join(rows),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='child':child(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],bool(int(sys.argv[5])))
 else:main(pathlib.Path(sys.argv[1]).resolve())
