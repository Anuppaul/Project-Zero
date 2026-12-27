"""Actual private Xorg same-session raw CSV, receipt and replay bundle."""
if not __debug__:raise RuntimeError('Assertions required')
import os,socket,subprocess as sp,sys,tempfile
from pathlib import Path
from test import H,P,AI,run,same
T,AG=H.T,H.AG
G,B=T.G,T.B
def main(exe,report):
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
       try:p,_=P.launch(Path(__file__).resolve().parent.parent/'r28ai/fixtures/bundle-publisher.elf',fd,mode,30,cookie=cookie,display=sock,preexec=AI.reject(74,16,4) if bad else None)
       finally:os.close(fd)
      children.append(p);w=B.wait(lambda:d.windows()[0] if d.windows() else None);d.focus(w);d.ring(w,0)
      d.click_canvas(w,435,94);d.ring(w,1);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest)
      d.resize(w,740,520);d.ring(w,7)
      d.click_canvas(w,435,154);d.ring(w,3);d.press(0xff0d,0xffe1)
      d.click_canvas(w,435,214);d.ring(w,5);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest)
      d.click_canvas(w,80,302);d.ring(w,6);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest)
      if mode=='summary':d.click_canvas(w,430,302)
      else:d.press(0xff1b)
      snaps=[(1,0,0),(1,10001,1),(0,0,0)];P.finish(p,8 if bad else 0)
      q=dest/'report.json';raw=q.read_bytes();assert raw==H.expected(snaps,mode);before=q.stat();authority=os.open(dest,os.O_RDONLY|os.O_DIRECTORY)
      try:run(exe,authority,q.name,raw[-128:].hex());same(q,raw,before)
      finally:os.close(authority)
      B.wait(lambda:not d.windows())
      label=f'actual Xorg {mode} '+('uncertain publication exact native recovery' if bad else 'already synchronized publication exact repeat recovery')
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
