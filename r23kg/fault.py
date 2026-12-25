"""External deterministic child fault checkpoints and actual production stalls."""
import csv,fcntl,os,pathlib,signal,socket,subprocess as sp,sys,tempfile,time
from test import PACK,INDEX,NATIVE,receive,authority
from layout import layout
R=pathlib.Path(__file__).resolve().parent
def children(pid):
 try:return [int(x) for x in pathlib.Path(f'/proc/{pid}/task/{pid}/children').read_text().split()]
 except FileNotFoundError:
  out=[]
  for x in pathlib.Path('/proc').iterdir():
   if x.name.isdecimal():
    try:
     if f'PPid:\t{pid}\n' in (x/'status').read_text():out.append(int(x.name))
    except (FileNotFoundError,PermissionError):pass
  return out
def observe(parent,stopped=False):
 until=time.monotonic()+4
 while time.monotonic()<until:
  for c in children(parent.pid):
   try:
    s=pathlib.Path(f'/proc/{c}/status').read_text()
    if not stopped or 'State:\tT' in s:return c
   except FileNotFoundError:pass
  assert parent.poll() is None,'parent exited early'
  time.sleep(.001)
 raise AssertionError('child not observed')
def no_packet(a):
 o,fd=receive(a);assert o==b'' and fd is None
def finish(p,a,rc):
 _,e=p.communicate(timeout=15);assert p.returncode==rc and e==b'',(p.returncode,e);no_packet(a)
def probe(exe,stage,kill):
 a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
 with a,b,tempfile.TemporaryFile() as f:
  f.write(PACK);f.seek(0);p=sp.Popen([exe],stdin=f,stdout=b,stderr=sp.PIPE);b.close()
  try:
   c=observe(p,True)
   fdnames={x.name:os.readlink(x) for x in pathlib.Path(f'/proc/{c}/fd').iterdir()}
   code=[n for n,v in fdnames.items() if 'memfd:pz-kg-'+stage+' ' in v]
   assert len(code)==1,(stage,fdnames)
   fd=os.open(f'/proc/{c}/fd/{code[0]}',os.O_RDONLY)
   try:assert fcntl.fcntl(fd,1034)==63 and os.fstat(fd).st_mode&0o777==0o500
   finally:os.close(fd)
   if stage!='admit':
    fd=os.open(f'/proc/{c}/fd/0',os.O_RDONLY)
    try:assert fcntl.fcntl(fd,1034)==63 and os.fstat(fd).st_size=={'consume':59326,'decode':41012,'index':194560}[stage]
    finally:os.close(fd)
   if kill:
    os.kill(c,signal.SIGKILL);finish(p,a,1);assert not pathlib.Path(f'/proc/{c}').exists()
   else:
    os.kill(c,signal.SIGCONT);_,e=p.communicate(timeout=15);assert p.returncode==0 and not e
    index,fd=receive(a);assert index==INDEX and fd is not None
    try:authority(fd)
    finally:os.close(fd)
  finally:
   if p.poll() is None:p.kill();p.communicate()
def actual(kind):
 a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
 with a,b:
  p=sp.Popen(NATIVE,stdin=sp.PIPE,stdout=b,stderr=sp.PIPE);b.close();start=time.monotonic()
  try:
   c=observe(p)
   # Wait for actual sealed admission to exec, blocked on open stdin.
   until=time.monotonic()+3
   while time.monotonic()<until:
    try:
     if 'memfd:pz-kg-admit ' in os.readlink(f'/proc/{c}/exe') and {x.name for x in pathlib.Path(f'/proc/{c}/fd').iterdir()}=={'0','1','2'}:
      time.sleep(.02);break
    except FileNotFoundError:pass
    time.sleep(.001)
   else:raise AssertionError('admission not execed')
   assert {x.name for x in pathlib.Path(f'/proc/{c}/fd').iterdir()}=={'0','1','2'}
   if kind=='child-kill':
    os.kill(c,signal.SIGKILL);p.stdin.close();p.stdin=None;finish(p,a,1);assert not pathlib.Path(f'/proc/{c}').exists()
   elif kind=='parent-kill':
    # Keep the input writer open so admission cannot exit on EOF. As a subreaper,
    # observe/reap the actual orphan's SIGKILL status (not merely absence).
    os.kill(p.pid,signal.SIGKILL);assert p.wait(timeout=3)==-9
    stop=time.monotonic()+2
    while time.monotonic()<stop:
     pid,status=os.waitpid(c,os.WNOHANG)
     if pid==c:
      assert os.waitstatus_to_exitcode(status)==-9;break
     time.sleep(.005)
    else:raise AssertionError('child remained live after parent kill')
    p.stdin.close();p.stdin=None;assert p.stderr.read()==b'';p.stderr.close();no_packet(a)
   else:
    # Keep stdin open: wait without communicate (which would close it).
    rc=p.wait(timeout=15);wall=time.monotonic()-start
    assert rc==1 and 9.5<=wall<=12,(rc,wall)
    p.stdin.close();p.stdin=None;assert p.stderr.read()==b'';p.stderr.close();no_packet(a);assert not pathlib.Path(f'/proc/{c}').exists()
    return wall
   return time.monotonic()-start
  finally:
   if p.poll() is None:p.kill();p.communicate()
def main(out):
 import ctypes
 lib=ctypes.CDLL(None,use_errno=True);assert lib.prctl(36,1,0,0,0)==0
 rows=[]
 with tempfile.TemporaryDirectory() as d:
  for stage in ('admit','consume','decode','index'):
   exe=pathlib.Path(d)/stage;exe.write_bytes(layout(stage));exe.chmod(0o755)
   for trial in range(3):probe(exe,stage,True);rows.append(('test-only '+stage+' child kill',trial,'pass',''))
   probe(exe,stage,False);rows.append(('test-only '+stage+' resume',0,'pass',''))
 for kind,count in [('child-kill',3),('parent-kill',3),('deadline',2)]:
  for i in range(count):rows.append(('production '+kind,i,'pass',actual(kind)))
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('scenario','trial','result','wall_seconds'));w.writerows(rows)
 print(len(rows),'fault trials passed (12 test-only kills, 4 resumes, 3 production child kills, 3 production parent kills, 2 production deadlines)')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
