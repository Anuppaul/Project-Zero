"""Actual private Xorg sealed workflows writing through granted directory fd."""
import os,socket,subprocess as sp,sys,tempfile,signal
from pathlib import Path
from publish_test import G,B,launch,finish,nofile,expect,cleanup
def main(exe,report):
 exe=Path(exe).resolve();report=Path(report);rows=[]
 def ok(n):rows.append(n);print(n,flush=True)
 B.setup_loopback()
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
    for mode,kind in [('summary','success'),('profile','success'),('summary','empty'),('profile','empty'),('summary','cancel'),('summary','disconnect')]:
     out=t/(mode+'-'+kind);out.mkdir(mode=0o700);fd=os.open(out,os.O_RDONLY|os.O_DIRECTORY)
     try:
      with socket.create_connection(('127.0.0.1',port),timeout=3) as sock:
       sock.setblocking(True);p,_=launch(exe,fd,mode,30,cookie=cookie,display=sock)
      children.append(p);w=B.wait(lambda:d.windows()[0] if d.windows() else None);d.focus(w);d.ring(w,0);nofile(out);snap=[]
      if kind!='empty':
       d.click_canvas(w,435,94);d.ring(w,1);d.click_canvas(w,255,302);d.ring(w,7);snap.append((1,0,0));nofile(out)
      if kind=='success':
       d.resize(w,740,520);d.ring(w,7)
       d.click_canvas(w,435,154);d.ring(w,3);d.press(0xff0d,0xffe1)
       d.click_canvas(w,435,214);d.ring(w,5);d.click_canvas(w,255,302);d.ring(w,7);snap.append((1,10001,1));nofile(out)
       d.click_canvas(w,80,302);d.ring(w,6);d.click_canvas(w,255,302);d.ring(w,7);snap.append((0,0,0));nofile(out)
       d.click_canvas(w,435,214);d.ring(w,5)
      if kind=='cancel':
       p.send_signal(signal.SIGTERM);finish(p,143);nofile(out)
      elif kind=='disconnect':
       d.killclient(d.d,w);d.sync(d.d,0);finish(p,5);nofile(out)
      else:
       d.click_canvas(w,430,302);finish(p,0);want=expect(out,snap,mode);assert len(list(out.iterdir()))==1
       if kind=='success':(report/(mode+'-report.receipt')).write_bytes(want);(report/(mode+'-report.json')).write_bytes(want[128:])
      B.wait(lambda:not d.windows())
      ok(f'actual Xorg native receipt {mode} {kind}: '+('exact atomic owner-only file' if kind in ('success','empty') else 'no published file'))
     finally:os.close(fd)
   finally:
    if d is not None:
     try:d.close(d.d)
     except Exception:pass
    for p in children:
     if p.poll() is None:p.kill();p.wait()
    if server.poll() is None:server.terminate();server.wait(timeout=5)
 (report/'xorg.txt').write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
