"""External fault tests, approved native supervisor only in jail."""
import ctypes,fcntl,importlib.util,os,select,signal,socket,struct,subprocess as sp,sys,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen_export',R.parent/'r28w/export_test.py')
E=importlib.util.module_from_spec(spec);spec.loader.exec_module(E)
D=E.D;P=D.P
sys.path.insert(0,str(R.parent/'r28x'))
from workflow import summary,profile,jsonline,G,B
def launch(exe,mode='summary',timeout=15,cookie=b'',stdout=sp.PIPE,extra=(),preexec=None,display=None,argv=None):
 a,b=socket.socketpair() if display is None else (None,display)
 if a:a.settimeout(10)
 try:keep=os.dup(3)
 except OSError:keep=None
 os.dup2(b.fileno(),3)
 try:p=sp.Popen(['chroot',str(exe.parent),'/'+exe.name]+([mode,str(timeout)] if argv is None else list(argv)),stdin=sp.PIPE,stdout=stdout,stderr=sp.PIPE,pass_fds=(3,*extra),preexec_fn=preexec)
 finally:
  if keep is not None:os.dup2(keep,3);os.close(keep)
  elif b.fileno()!=3:os.close(3)
  if display is None:b.close()
 if cookie is not None:
  try:p.stdin.write(cookie);p.stdin.close()
  except BrokenPipeError:pass
  p.stdin=None
 return p,a
def finish(p,code,want=b'',limit=12):
 if p.stdin is not None:
  try:p.stdin.close()
  except BrokenPipeError:pass
  p.stdin=None
 out,err=p.communicate(timeout=limit);assert p.returncode==code and not err and (out==want if p.stdout is not None else out is None),(p.returncode,code,out,err);return out
def no_report(p):assert p.poll() is None and not select.select([p.stdout],[],[],.12)[0]
def cleanup(p,a):
 if p and p.poll() is None:p.kill();p.wait()
 if a:a.close()
def normal(exe,mode):
 p,a=launch(exe,mode)
 try:
  D.setup(a);no_report(p);E.action(a,435,94,b'Export writes');E.action(a);no_report(p)
  E.action(a,435,154,b'Export writes');E.action(a);E.action(a,80,302,b'Export writes');E.action(a);no_report(p)
  D.wm(a);rows=[(1,0,0),(1,1,0),(0,0,0)]
  finish(p,0,jsonline(summary(rows) if mode=='summary' else profile(rows)))
 finally:cleanup(p,a)
def overflow(exe,mode):
 p,a=launch(exe,mode,60)
 try:
  D.setup(a);seq=11
  def req():
   nonlocal seq
   while True:
    q=P.req(a);seq=(seq+1)&65535
    if q[0]!=43:return q
    a.sendall(P.reply(seq))
  for i in range(3121):
   E.click(a)
   try:
    assert req()[0]==61
    xs=[req() for _ in range(27)]
    if i<3120:assert b'Exported CSV row.' in xs[-1],(i,xs[-1])
   except (ConnectionError,AssertionError):
    if i!=3120:raise
  finish(p,6)
 finally:cleanup(p,a)
def case(exe,name):
 p=a=None;rd=wr=None
 try:
  if name in ('summary','profile'):normal(exe,name);return
  if name in ('summary overflow','profile overflow'):overflow(exe,name.split()[0]);return
  if name=='missed display descriptor':
   z=sp.run(['chroot',str(exe.parent),'/'+exe.name,'summary','5'],input=b'',capture_output=True,timeout=4);assert z.returncode==1 and not z.stdout and not z.stderr;return
  if name in ('regular stdout','device stdout'):
   if name=='regular stdout':f=tempfile.TemporaryFile();f.write(b'sentinel');f.flush()
   else:f=open('/dev/null','wb')
   with f:
    p,a=launch(exe,stdout=f);finish(p,1);assert a.recv(1)==b''
    if name=='regular stdout':f.seek(0);assert f.read()==b'sentinel'
   return
  if name in ('full output deadline','full output cancel','full output drain','broken output'):
   rd,wr=os.pipe();before=E.flags(wr)
   if name=='broken output':os.close(rd);rd=None
   else:count=E.fill(wr)
   p,a=launch(exe,timeout=2 if name=='full output deadline' else 15,stdout=wr);D.setup(a);E.action(a);t=time.monotonic();D.wm(a)
   if name=='broken output':finish(p,3);return
   if name=='full output deadline':
    finish(p,4,limit=5);assert 1.2<=time.monotonic()-t<=3.6
   elif name=='full output cancel':
    time.sleep(.25);p.send_signal(signal.SIGTERM);finish(p,143,limit=3)
   else:
    time.sleep(.25);assert p.poll() is None
    assert E.exact(rd,count)==b'z'*count
    finish(p,0,limit=3);want=jsonline(summary([(0,0,0)]));assert E.exact(rd,len(want))==want and not E.ready(rd);assert E.flags(wr)==before;return
   assert E.exact(rd,count)==b'z'*count and not E.ready(rd) and E.flags(wr)==before;return
  if name=='unrelated inherited descriptor':
   rd,wr=os.pipe();p,a=launch(exe,extra=(wr,));os.close(wr);wr=None;D.setup(a);assert E.ready(rd) and os.read(rd,1)==b'';D.wm(a);finish(p,0,jsonline(summary([])));return
  if name=='inherited ignored and blocked SIGTERM':
   def preexec():signal.signal(signal.SIGTERM,signal.SIG_IGN);signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGTERM,signal.SIGINT,signal.SIGCHLD})
   p,a=launch(exe,preexec=preexec);D.setup(a);p.send_signal(signal.SIGTERM);finish(p,143);return
  if name=='parent death kills children':
   c=ctypes.CDLL(None,use_errno=True);assert c.prctl(36,1,0,0,0)==0
   p,a=launch(exe);D.setup(a);p.kill();finish(p,-signal.SIGKILL)
   statuses=[];end=time.monotonic()+4
   while len(statuses)<2 and time.monotonic()<end:
    try:pid,st=os.waitpid(-1,os.WNOHANG)
    except ChildProcessError:break
    if pid:statuses.append(st)
    else:time.sleep(.02)
   assert len(statuses)==2 and all(os.WIFSIGNALED(x) and os.WTERMSIG(x)==signal.SIGKILL for x in statuses),statuses
   return
  if name=='named FIFO publication':
   with tempfile.TemporaryDirectory() as t:
    fifo=Path(t)/'result';os.mkfifo(fifo,0o600);rd=os.open(fifo,os.O_RDONLY|os.O_NONBLOCK);wr=os.open(fifo,os.O_WRONLY);before=E.flags(wr)
    p,a=launch(exe,stdout=wr);D.setup(a);E.action(a);D.wm(a);finish(p,0);want=jsonline(summary([(0,0,0)]));assert E.exact(rd,len(want))==want and E.flags(wr)==before
   return
  if name=='maximum deadline accepted':
   p,a=launch(exe,timeout=3600);D.setup(a);D.wm(a);finish(p,0,jsonline(summary([])));return
  if name=='cookie deadline':
   t=time.monotonic();p,a=launch(exe,timeout=1,cookie=None);assert p.wait(timeout=4)==4 and .8<=time.monotonic()-t<=2.5;finish(p,4);return
  if name=='bad cookie':p,a=launch(exe,cookie=b'x');finish(p,5);return
  if name in ('silent setup timeout','cookie SIGINT','cookie SIGTERM'):
   t=time.monotonic();p,a=launch(exe,timeout=1 if name=='silent setup timeout' else 15,cookie=None if name!='silent setup timeout' else b'')
   if name=='silent setup timeout':
    P.take(a,12);finish(p,4,limit=4);assert .8<=time.monotonic()-t<=2.5
   else:
    time.sleep(.2);p.send_signal(signal.SIGINT if name.endswith('SIGINT') else signal.SIGTERM)
    assert p.wait(timeout=3)==(130 if name.endswith('SIGINT') else 143);finish(p,p.returncode)
   return
  p,a=launch(exe);D.setup(a)
  if name=='empty':D.wm(a);finish(p,0,jsonline(summary([])))
  elif name=='producer disconnect after export':
   E.action(a);no_report(p);a.shutdown(socket.SHUT_RDWR);finish(p,5)
  elif name=='producer protocol failure':
   a.sendall(bytes([0])+bytes(31));finish(p,5)
  elif name in ('mapped SIGINT','mapped SIGTERM'):
   E.action(a);no_report(p);p.send_signal(signal.SIGINT if name.endswith('SIGINT') else signal.SIGTERM);finish(p,130 if name.endswith('SIGINT') else 143)
  else:raise AssertionError(name)
 finally:
  cleanup(p,a)
  if rd is not None:os.close(rd)
  if wr is not None:os.close(wr)
NAMES=('summary','profile','empty','producer disconnect after export','producer protocol failure','bad cookie','cookie deadline','maximum deadline accepted','named FIFO publication','silent setup timeout','cookie SIGINT','cookie SIGTERM','mapped SIGINT','mapped SIGTERM','full output deadline','full output cancel','full output drain','broken output','regular stdout','device stdout','missed display descriptor','unrelated inherited descriptor','inherited ignored and blocked SIGTERM','parent death kills children','summary overflow','profile overflow')
def main(exe,report):
 import concurrent.futures
 def task(n):
  z=sp.run([sys.executable,'-B',__file__,str(exe),str(report),n],capture_output=True,timeout=80)
  assert z.returncode==0,(n,z.stdout,z.stderr);return 'native supervisor '+n
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(task,NAMES))
 Path(report).write_text('\n'.join(rows)+'\n');print('\n'.join(rows),flush=True)
if __name__=='__main__':
 exe=Path(sys.argv[1]).resolve();report=Path(sys.argv[2])
 if len(sys.argv)>3:
  c=ctypes.CDLL(None,use_errno=True);assert c.prctl(36,1,0,0,0)==0
  case(exe,sys.argv[3])
  try:os.waitpid(-1,os.WNOHANG)
  except ChildProcessError:pass
  else:raise AssertionError('supervisor left an adopted descendant')
 else:main(exe,report)
