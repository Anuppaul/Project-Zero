"""Actual private authenticated Xorg idle, stall, resume and cancellation tests."""
import importlib.util,os,select,signal,socket,subprocess as sp,sys,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen_geometry',R.parent/'r28t/gui_test.py')
T=importlib.util.module_from_spec(spec);spec.loader.exec_module(T)
B=T.B;D=T.Display
def main(exe,report):
 rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 B.setup_loopback()
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);cookie=os.urandom(16);num=next(i for i in range(97,200) if not Path(f'/tmp/.X{i}-lock').exists());port=6000+num
  auth=t/'auth';auth.write_bytes(B.auth_record(cookie,num));auth.chmod(0o600)
  os.environ.update(DISPLAY=f'127.0.0.1:{num}',XAUTHORITY=str(auth))
  with (t/'server.out').open('wb') as log:
   server=sp.Popen(['Xorg',f':{num}','-config',str(B.R/'xorg.conf'),'-noreset','-nolisten','unix','-nolisten','local','-listen','tcp','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=log,stderr=log)
   procs=[];stopped=False
   def stop():
    nonlocal stopped
    server.send_signal(signal.SIGSTOP);stopped=True
   def resume():
    nonlocal stopped
    if stopped:server.send_signal(signal.SIGCONT);stopped=False
   try:
    def ready():
     if server.poll() is not None:raise AssertionError((t/'server.out').read_text())
     try:socket.create_connection(('127.0.0.1',port),timeout=.2).close();return True
     except OSError:return False
    B.wait(ready);d=D();d.press(0xffc9);ok('private authenticated real Xorg liveness lab')
    def app():
     p=B.launch(exe,port,cookie);procs.append(p)
     def seen():
      assert p.poll() is None,(p.returncode,p.stderr.read() if p.poll() is not None else b'')
      w=d.windows();return w[0] if w else None
     w=B.wait(seen);d.focus(w);d.ring(w,0)
     # A real Tab proves initial map completed before idle testing.
     d.press(0xff09);d.ring(w,1);return p,w
    def finish(p,code,maximum=5):
     assert p.wait(timeout=maximum)==code and p.stdout.read()==b'' and not p.stderr.read(),p.returncode
    p,w=app();d.press(0xff0d);d.ring(w,1);d.click_canvas(w,255,302)
    assert select.select([p.stdout],[],[],4)[0] and p.stdout.read(21)==B.row(1,0,0);d.ring(w,7);before=d.canvas(w)
    time.sleep(11.5)
    assert p.poll() is None and d.canvas(w)==before and not select.select([p.stdout],[],[],.08)[0]
    d.press(0xff0d);assert select.select([p.stdout],[],[],4)[0] and p.stdout.read(21)==B.row(1,0,0);ok('real healthy idle window survives two heartbeat periods and remains interactive')
    p.send_signal(signal.SIGTERM);finish(p,143);B.wait(lambda:not d.windows());ok('real mapped window SIGTERM exits 143 without implicit CSV')
    p,w=app();p.send_signal(signal.SIGINT);finish(p,130);B.wait(lambda:not d.windows());ok('real mapped window SIGINT exits 130 without implicit CSV')
    # Stop only the private disposable Xorg, not the host desktop.
    p,w=app();stop();t0=time.monotonic()
    try:finish(p,4,12);elapsed=time.monotonic()-t0;assert 5.5<=elapsed<=10.5,elapsed
    finally:resume()
    d.sync(d.d,0);B.wait(lambda:not d.windows());ok('real stopped Xorg live connection exits 4 on heartbeat deadline')
    stop();t0=time.monotonic()
    try:
     p=B.launch(exe,port,cookie);procs.append(p);finish(p,4,6);elapsed=time.monotonic()-t0;assert 2.5<=elapsed<=5.0,elapsed
    finally:resume()
    d.sync(d.d,0);B.wait(lambda:not d.windows());ok('real stopped Xorg initial setup exits 4 without implicit CSV')
    stop()
    try:
     p=B.launch(exe,port,cookie);procs.append(p);time.sleep(.2);p.send_signal(signal.SIGTERM);finish(p,143,2)
    finally:resume()
    d.sync(d.d,0);B.wait(lambda:not d.windows());ok('real stopped Xorg pending setup cancellable by SIGTERM')
    p,w=app();d.wm(w,d.atom('WM_PROTOCOLS'),d.atom('WM_DELETE_WINDOW'));finish(p,0);B.wait(lambda:not d.windows());ok('resumed server accepts new native session and normal WM close')
    d.close(d.d)
   finally:
    resume()
    for p in procs:
     if p.poll() is None:p.kill();p.wait()
    server.terminate();server.wait(timeout=5)
 Path(report).write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*map(lambda p:Path(p).resolve(),sys.argv[1:]))
