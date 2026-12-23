"""Real stopped/blocked workers, absolute monotonic expiry and unexpected parent death."""
import ctypes,os,pathlib,time,tempfile,signal,csv
import test as x
R=pathlib.Path(__file__).resolve().parent
rows=[]
def stopped(pid):
 end=time.monotonic()+1
 while time.monotonic()<end:
  try:
   state=next(l.split()[1] for l in pathlib.Path(f'/proc/{pid}/status').read_text().splitlines() if l.startswith('State:'))
   if state=='T':return
  except (FileNotFoundError,StopIteration):break
  time.sleep(.002)
 raise AssertionError('process not stopped')
def subreap(pid):
 end=time.monotonic()+2
 while time.monotonic()<end:
  try:k,status=os.waitpid(pid,os.WNOHANG)
  except ChildProcessError:
   time.sleep(.005);continue
  if k:return status
  time.sleep(.005)
 # Clean up any unexpectedly surviving adopted worker before failing.
 try:os.kill(pid,signal.SIGKILL)
 except ProcessLookupError:pass
 try:os.waitpid(pid,0)
 except ChildProcessError:pass
 raise AssertionError('orphan was not terminated promptly')
def suite():
 libc=ctypes.CDLL(None,use_errno=True)
 x.ck(libc.prctl(36,1,0,0,0)==0,'external harness subreaper')
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp);d,fd=x.root(t,'authority');path=x.Handoff()
  try:
   p=x.start(path,fd)
   try:
    x.transact(path,op='a',ticket=x.A[0][0],record=x.T[0]);x.idle(p)
    for mode in ('interrupt','across-deadline'):
     with path.connect() as s:
      start=time.monotonic();s.sendall(b'x');worker=x.stop_child(p)
      if mode=='interrupt':
       for _ in range(3):
        time.sleep(.4);os.kill(p.pid,signal.SIGSTOP);stopped(p.pid);time.sleep(.45);os.kill(p.pid,signal.SIGCONT)
       resume=time.monotonic()
      else:
       os.kill(p.pid,signal.SIGSTOP);stopped(p.pid)
       time.sleep(6.15);os.kill(p.pid,signal.SIGCONT);resume=time.monotonic()
      x.ck(x.recv(s)==b'','stopped worker connection closes')
      now=time.monotonic();elapsed=now-start;after=now-resume
      rows.append((mode,elapsed,after))
      x.ck(5.5<=elapsed<=7.5,('absolute deadline',mode,elapsed))
      if mode=='across-deadline':x.ck(after<1,('expired timer prompt on resume',after))
     x.idle(p);x.ck(not pathlib.Path(f'/proc/{worker}').exists(),'reaped worker')
     x.valid(path,0,bytes(32),x.T[0]);x.idle(p)
   finally:
    if p.poll() is None:os.kill(p.pid,signal.SIGCONT);x.finish(p)
   # Restart each time, kill parent during an incomplete request. A stopped worker cannot self-exit on its alarm.
   for i in range(12):
    p=x.start(path,fd)
    with path.connect() as s:
     s.sendall(b'x');worker=x.wait_child(p);time.sleep(.025)
     if i%2==0:os.kill(worker,signal.SIGSTOP);stopped(worker)
     start=time.monotonic();p.kill();x.ck(p.wait(timeout=2)==-signal.SIGKILL,'parent killed externally')
     status=subreap(worker);elapsed=time.monotonic()-start
     rows.append(('parent-kill-stopped' if i%2==0 else 'parent-kill-blocked',elapsed,0))
     x.ck(os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGKILL,'worker parent-death signal')
     x.ck(elapsed<2,'parent-death termination within bound')
     x.ck(x.recv(s)==b'','peer closed after orphan termination')
     x.ck(not pathlib.Path(f'/proc/{worker}').exists(),'adopted worker reaped')
     x.ck((d/'active.pkg').read_bytes()==x.A[0][0],'prior committed ticket unchanged')
    p.stdout.close();p.stderr.close()
   p=x.start(path,fd)
   try:
    x.valid(path,0,bytes(32),x.T[0]);x.transact(path,op='a',ticket=x.A[0][1],record=x.T[1])
    x.ck((d/'active.pkg').read_bytes()==x.A[0][1],'restart accepts next signed advance')
   finally:x.finish(p)
  finally:path.close();os.close(fd)
 with (R/'run/lifecycle.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['scenario','elapsed_s','after_resume_s']);w.writerows(rows)
 print('TOTAL',x.checks,'lifecycle assertions')
if __name__=='__main__':suite()
