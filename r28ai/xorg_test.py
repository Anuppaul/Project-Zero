"""Actual private Xorg same-session raw CSV, receipt and replay bundle."""
if not __debug__:raise RuntimeError('Assertions required')
import os,socket,subprocess as sp,sys,tempfile
from pathlib import Path
from test import H,P,verify
T,AG=H.T,H.AG
G,B=T.G,T.B
def main(exe,ins,report):
 B.setup_loopback();rows=[]
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);cookie=os.urandom(16);num=next(i for i in range(97,200) if not Path(f'/tmp/.X{i}-lock').exists());port=6000+num
  auth=t/'auth';auth.write_bytes(B.auth_record(cookie,num));auth.chmod(0o600)
  os.environ.update(DISPLAY=f'127.0.0.1:{num}',XAUTHORITY=str(auth))
  with (t/'server.out').open('wb') as log:
   server=sp.Popen(['Xorg',f':{num}','-config',str(B.R/'xorg.conf'),'-noreset','-nolisten','unix','-nolisten','local','-listen','tcp','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=log,stderr=log)
   d=None;children=[]
   try:
    def ready():
     if server.poll() is not None:raise AssertionError((t/'server.out').read_text())
     try:socket.create_connection(('127.0.0.1',port),timeout=.2).close();return True
     except OSError:return False
    B.wait(ready);d=G.Display();d.press(0xffc9)
    for mode in ('summary','profile'):
     for bad in (False,True):
      with socket.create_connection(('127.0.0.1',port),timeout=3) as sock:
       sock.setblocking(True);dest=t/(mode+str(bad));dest.mkdir(mode=0o700);fd=os.open(dest,os.O_RDONLY|os.O_DIRECTORY)
       try:p,_=P.launch(exe,fd,mode,30,cookie=cookie,display=sock,preexec=AG.AF.AE.deny(21) if bad else None)
       finally:os.close(fd)
      children.append(p);w=B.wait(lambda:d.windows()[0] if d.windows() else None);d.focus(w);d.ring(w,0)
      d.click_canvas(w,435,94);d.ring(w,1);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest)
      d.resize(w,740,520);d.ring(w,7)
      d.click_canvas(w,435,154);d.ring(w,3);d.press(0xff0d,0xffe1)
      d.click_canvas(w,435,214);d.ring(w,5);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest)
      d.click_canvas(w,80,302);d.ring(w,6);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest)
      if mode=='summary':d.click_canvas(w,430,302)
      else:d.press(0xff1b)
      if bad:P.finish(p,5);P.nofile(dest)
      else:
       snaps=[(1,0,0),(1,10001,1),(0,0,0)];P.finish(p,0);verify(dest/'report.json',snaps,mode,ins)
      B.wait(lambda:not d.windows())
      label=f'actual Xorg {mode} '+('failed export no bundle' if bad else 'exact durable same-session source/receipt/replay bundle')
      rows.append(label);print(label,flush=True)
   finally:
    if d is not None:
     try:d.close(d.d)
     except Exception:pass
    for p in children:
     if p.poll() is None:p.kill();p.wait()
    if server.poll() is None:server.terminate();server.wait(timeout=5)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
