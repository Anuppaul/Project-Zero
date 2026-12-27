"""Actual private Xorg source capture and separate sealed v3 receipt workflows."""
if not __debug__:raise RuntimeError('Assertions required')
import os,socket,subprocess as sp,sys,tempfile
from pathlib import Path
from test import AF,P,ROOT,check,csv,receipt
G,B=P.G,P.B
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
    def actions():
     w=B.wait(lambda:d.windows()[0] if d.windows() else None);d.focus(w);d.ring(w,0)
     d.click_canvas(w,435,94);d.ring(w,1);d.click_canvas(w,255,302);d.ring(w,7)
     d.resize(w,740,520);d.ring(w,7)
     d.click_canvas(w,435,154);d.ring(w,3);d.press(0xff0d,0xffe1)
     d.click_canvas(w,435,214);d.ring(w,5);d.click_canvas(w,255,302);d.ring(w,7)
     d.click_canvas(w,80,302);d.ring(w,6);d.click_canvas(w,255,302);d.ring(w,7)
     d.click_canvas(w,430,302)
    # Capture the actual kernel stdout bytes from strict-v8 in its own run.
    p=B.launch(ROOT/'r28ae/fixtures/strict-v8.elf',port,cookie);children.append(p)
    actions();data,err=p.communicate(timeout=8);assert p.returncode==0 and not err
    expected=[(1,0,0),(1,10001,1),(0,0,0)]
    assert data==csv(expected);B.wait(lambda:not d.windows())
    rows.append('actual private Xorg strict-v8 independent stdout capture exact 63 bytes')
    print(rows[-1],flush=True)
    for mode in ('summary','profile'):
     out=t/mode;out.mkdir(mode=0o700);fd=os.open(out,os.O_RDONLY|os.O_DIRECTORY)
     try:
      with socket.create_connection(('127.0.0.1',port),timeout=3) as sock:
       sock.setblocking(True);p,_=P.launch(ROOT/'r28af/fixtures/receipt-v3.elf',fd,mode,30,name='result',cookie=cookie,display=sock)
      children.append(p);actions();P.finish(p,0);B.wait(lambda:not d.windows())
      rec=(out/'result').read_bytes();assert rec==receipt(expected,mode)
      check(exe,rec,data,isolated=True)
      check(exe,rec,data[:-21],7,isolated=True)
      rows.append('actual private Xorg '+mode+' independently captured matching stream proof; missing row rejected')
      print(rows[-1],flush=True)
     finally:os.close(fd)
   finally:
    if d is not None:
     try:d.close(d.d)
     except Exception:pass
    for p in children:
     if p.poll() is None:p.kill();p.wait()
    if server.poll() is None:server.terminate();server.wait(timeout=5)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
