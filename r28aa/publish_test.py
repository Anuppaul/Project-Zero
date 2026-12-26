"""External descriptor and state-transition oracle. Native publisher only in jail."""
import hashlib,struct,ctypes,fcntl,os,signal,socket,stat,subprocess as sp,sys,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r28y'))
from supervisor_test import D,E,summary,profile,jsonline,G,B
def spawn(exe,args,dirfd=None,display=None,cookie=b'',extra=(),preexec=None):
 a,b=socket.socketpair() if display is None else (None,display)
 if a:a.settimeout(10)
 # Move sources and backups above all destination slots, avoiding collisions.
 targets={3:b.fileno()}
 if dirfd is not None:targets[4]=dirfd
 backups={};sources={}
 for dest,src in targets.items():sources[dest]=fcntl.fcntl(src,fcntl.F_DUPFD_CLOEXEC,20)
 for dest in targets:
  try:backups[dest]=fcntl.fcntl(dest,fcntl.F_DUPFD_CLOEXEC,20)
  except OSError:backups[dest]=None
 for dest,src in sources.items():os.dup2(src,dest)
 try:p=sp.Popen(['chroot',str(exe.parent),'/'+exe.name,*args],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple(targets)+tuple(extra),preexec_fn=preexec)
 finally:
  for dest,backup in backups.items():
   if backup is not None:os.dup2(backup,dest);os.close(backup)
   else:os.close(dest)
  for src in sources.values():os.close(src)
  if display is None:b.close()
 if cookie is not None:
  try:p.stdin.write(cookie);p.stdin.close()
  except BrokenPipeError:pass
  p.stdin=None
 return p,a
def launch(exe,dirfd,mode='summary',seconds=15,name='report.json',**kw):
 return spawn(exe,[mode,str(seconds),name],dirfd,**kw)
def finish(p,code,limit=12):
 if p.stdin is not None:
  try:p.stdin.close()
  except BrokenPipeError:pass
  p.stdin=None
 out,err=p.communicate(timeout=limit);assert p.returncode==code and not out and not err,(p.returncode,code,out,err)
def cleanup(p,a):
 if p and p.poll() is None:p.kill();p.wait()
 if a:a.close()
def envelope(raw,mode='summary'):
 producer=bytes.fromhex('fd698d3da5f3a257a95de59b823c3ac95488ab46ba806d93138a20e295c47a82')
 consumer=bytes.fromhex({'summary':'7ae6bfe9e7505a8b7139afb02a1b9e27f87aebf896c72f154b271dd4fdfbdb4f','profile':'aeae9a2f6247be282e4dd8500d60c8db5fb1d4b693cc0eb01937be1fa6491caf'}[mode])
 return struct.pack('<8s6I',b'PZWRCP01',1,int(mode=='profile'),0,0,len(raw),0)+producer+consumer+hashlib.sha256(raw).digest()+raw
def expect(path,rows,mode='summary',name='report.json'):
 p=path/name;want=envelope(jsonline(summary(rows) if mode=='summary' else profile(rows)),mode)
 assert p.read_bytes()==want and stat.S_IMODE(p.stat().st_mode)==0o600 and p.stat().st_nlink==1
 return want
def nofile(path):assert not list(path.iterdir()),list(path.iterdir())
def resync(exe,fd,name,hexstr,code=0,preexec=None):
 p,a=spawn(exe,['resync',name,hexstr],fd,preexec=preexec)
 try:finish(p,code);assert a.recv(1)==b''
 finally:cleanup(p,a)
def run(exe,name):
 with tempfile.TemporaryDirectory() as t:
  d=Path(t);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);p=a=None
  try:
   if name in ('summary','profile','empty','max name'):
    mode='profile' if name=='profile' else 'summary';filename='A'*64 if name=='max name' else 'report.json'
    p,a=launch(exe,fd,mode,name=filename);D.setup(a);nofile(d);rows=[]
    if name!='empty':
     E.action(a,435,94,b'Export writes');E.action(a);rows.append((1,0,0));nofile(d)
     E.action(a,435,154,b'Export writes');E.action(a);rows.append((1,1,0));nofile(d)
     E.action(a,80,302,b'Export writes');E.action(a);rows.append((0,0,0));nofile(d)
    D.wm(a);finish(p,0);want=expect(d,rows,mode,filename);assert list(d.iterdir())==[d/filename]
    resync(exe,fd,filename,want.hex());return
   if name.startswith('existing '):
    q=d/'report.json';kind=name.split()[1]
    if kind=='regular':q.write_bytes(b'sentinel')
    elif kind=='symlink':q.symlink_to('absent')
    elif kind=='directory':q.mkdir()
    elif kind=='fifo':os.mkfifo(q)
    p,a=launch(exe,fd);finish(p,7);assert a.recv(1)==b'' and list(d.iterdir())==[q]
    if kind=='regular':assert q.read_bytes()==b'sentinel'
    if kind=='symlink':assert q.is_symlink() and os.readlink(q)=='absent'
    return
   if name in ('target race','target symlink race'):
    p,a=launch(exe,fd);D.setup(a);E.action(a);nofile(d);q=d/'report.json'
    if name=='target race':q.write_bytes(b'competing bytes')
    else:q.symlink_to('absent')
    D.wm(a);finish(p,7);assert list(d.iterdir())==[q]
    if name=='target race':assert q.read_bytes()==b'competing bytes'
    else:assert q.is_symlink() and os.readlink(q)=='absent'
    return
   if name=='directory rename':
    sub=d/'original';sub.mkdir();sfd=os.open(sub,os.O_RDONLY|os.O_DIRECTORY)
    try:
     p,a=launch(exe,sfd);D.setup(a);E.action(a);nofile(sub)
     moved=d/'renamed';sub.rename(moved);sub.mkdir();D.wm(a);finish(p,0)
     expect(moved,[(0,0,0)]);nofile(sub)
    finally:os.close(sfd)
    return
   if name=='concurrent no-replace':
    q,b=launch(exe,fd)
    try:
     D.setup(b);p,a=launch(exe,fd);D.setup(a);E.action(a);E.action(b,435,94,b'Export writes');E.action(b);nofile(d)
     D.wm(a);D.wm(b);codes=[p.wait(timeout=8),q.wait(timeout=8)];assert sorted(codes)==[0,7],codes
     finish(p,codes[0]);finish(q,codes[1]);expect(d,[(0,0,0)] if codes[0]==0 else [(1,0,0)]);assert len(list(d.iterdir()))==1
    finally:cleanup(q,b)
    return
   if name in ('missing authority','regular authority','O_PATH authority','writable by group authority'):
    sf=None
    if name=='missing authority':use=None
    elif name=='regular authority':
     q=d/'sentinel';q.write_bytes(b'keep');sf=os.open(q,os.O_RDONLY);use=sf
    elif name=='O_PATH authority':sf=os.open(d,os.O_PATH|os.O_DIRECTORY);use=sf
    else:d.chmod(0o770);use=fd
    try:p,a=launch(exe,use);finish(p,1);assert a.recv(1)==b''
    finally:
     if sf is not None:os.close(sf)
    if name=='regular authority':assert q.read_bytes()==b'keep'
    else:nofile(d)
    return
   if name=='unrelated descriptor':
    rd,wr=os.pipe();high=fcntl.fcntl(wr,fcntl.F_DUPFD_CLOEXEC,30);os.close(wr)
    try:
     p,a=launch(exe,fd,extra=(high,));os.close(high);high=None;D.setup(a)
     assert E.ready(rd) and os.read(rd,1)==b'';D.wm(a);finish(p,0);expect(d,[])
    finally:
     if high is not None:os.close(high)
     os.close(rd)
    return
   if name=='restrictive umask':
    p,a=launch(exe,fd,preexec=lambda:os.umask(0o777));D.setup(a);D.wm(a);finish(p,0);expect(d,[]);return
   if name.startswith('resync '):
    q=d/'report.json';kind=name.removeprefix('resync ');want=envelope(b'expected exact bytes\n')
    if kind=='missing':resync(exe,fd,q.name,want.hex(),9);nofile(d);return
    if kind=='symlink':q.symlink_to('absent');resync(exe,fd,q.name,want.hex(),9);assert q.is_symlink();return
    if kind=='directory':q.mkdir(mode=0o700);resync(exe,fd,q.name,want.hex(),9);return
    if kind=='fifo':os.mkfifo(q,0o600);resync(exe,fd,q.name,want.hex(),9);return
    if kind=='640-byte exact':want=envelope(bytes(range(256))*2)
    q.write_bytes(want);q.chmod(0o600)
    if kind=='invalid receipt':
     bad=bytes([want[0]^1])+want[1:];q.write_bytes(bad);resync(exe,fd,q.name,bad.hex(),9);assert q.read_bytes()==bad;return
    if kind=='hardlink':os.link(q,d/'other')
    if kind=='wrong mode':q.chmod(0o644)
    if kind=='no display descriptor':
     source=fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,20)
     try:backup=fcntl.fcntl(4,fcntl.F_DUPFD_CLOEXEC,20)
     except OSError:backup=None
     os.dup2(source,4);os.close(source)
     try:
      z=sp.run(['chroot',str(exe.parent),'/'+exe.name,'resync',q.name,want.hex()],input=b'',capture_output=True,pass_fds=(4,),timeout=6);assert z.returncode==0 and not z.stdout and not z.stderr
     finally:
      if backup is not None:os.dup2(backup,4);os.close(backup)
      else:os.close(4)
    elif kind in ('wrong bytes','wrong size','hardlink','wrong mode'):
     supplied=(envelope(b'X'+want[129:]) if kind=='wrong bytes' else envelope(want[128:]+b'x') if kind=='wrong size' else want);resync(exe,fd,q.name,supplied.hex(),9)
    else:resync(exe,fd,q.name,want.hex())
    assert q.read_bytes()==want
    return
   if name=='producer bad cookie':p,a=launch(exe,fd,cookie=b'x');finish(p,5);nofile(d);return
   if name=='deadline':
    p,a=launch(exe,fd,seconds=1,cookie=None);s=time.monotonic();assert p.wait(timeout=4)==4 and .75<=time.monotonic()-s<=2.5;finish(p,4);nofile(d);return
   if name=='consumer overflow':
    p,a=launch(exe,fd,seconds=60);D.setup(a);seq=11
    def req():
     nonlocal seq
     while True:
      q=D.P.req(a);seq=(seq+1)&65535
      if q[0]!=43:return q
      a.sendall(D.P.reply(seq))
    for i in range(3121):
     E.click(a)
     try:
      assert req()[0]==61;xs=[req() for _ in range(27)]
      if i<3120:assert b'Exported CSV row.' in xs[-1]
     except (ConnectionError,AssertionError):
      if i!=3120:raise
    finish(p,6);nofile(d);return
   p,a=launch(exe,fd);D.setup(a);E.action(a);nofile(d)
   if name=='producer disconnect':a.shutdown(socket.SHUT_RDWR);finish(p,5)
   elif name=='SIGINT':p.send_signal(signal.SIGINT);finish(p,130)
   elif name=='SIGTERM':p.send_signal(signal.SIGTERM);finish(p,143)
   elif name=='parent SIGKILL':
    p.kill();finish(p,-signal.SIGKILL);states=[];end=time.monotonic()+4
    while len(states)<2 and time.monotonic()<end:
     try:pid,status=os.waitpid(-1,os.WNOHANG)
     except ChildProcessError:break
     if pid:states.append(status)
     else:time.sleep(.02)
    assert len(states)==2 and all(os.WIFSIGNALED(x) and os.WTERMSIG(x)==signal.SIGKILL for x in states),states
   else:raise AssertionError(name)
   nofile(d)
  finally:cleanup(p,a);os.close(fd)
NAMES=('summary','profile','empty','max name','existing regular','existing symlink','existing directory','existing fifo','target race','target symlink race','directory rename','concurrent no-replace','missing authority','regular authority','O_PATH authority','writable by group authority','unrelated descriptor','restrictive umask','resync exact','resync no display descriptor','resync 640-byte exact','resync missing','resync symlink','resync directory','resync fifo','resync wrong bytes','resync wrong size','resync hardlink','resync wrong mode','resync invalid receipt','producer bad cookie','deadline','consumer overflow','producer disconnect','SIGINT','SIGTERM','parent SIGKILL')
def main(exe,report):
 import concurrent.futures
 def task(n):
  z=sp.run([sys.executable,'-B',__file__,str(exe),str(report),n],capture_output=True,timeout=85)
  assert z.returncode==0,(n,z.stdout,z.stderr);return 'native receipt publication '+n
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(task,NAMES))
 Path(report).write_text('\n'.join(rows)+'\n');print('\n'.join(rows),flush=True)
if __name__=='__main__':
 exe=Path(sys.argv[1]).resolve();report=Path(sys.argv[2])
 if len(sys.argv)>3:
  c=ctypes.CDLL(None,use_errno=True);assert c.prctl(36,1,0,0,0)==0
  run(exe,sys.argv[3])
  try:os.waitpid(-1,os.WNOHANG)
  except ChildProcessError:pass
  else:raise AssertionError('abandoned adopted child')
 else:main(exe,report)
