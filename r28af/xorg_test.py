"""Actual private Xorg, real sealed native publisher/producer/consumer."""
if not __debug__:raise RuntimeError("Assertions required")
import os,socket,subprocess as sp,sys,tempfile
from pathlib import Path
from test import P,AE,expected,ROOT
deny,inspect=AE.deny,AE.inspect
G,B=P.G,P.B
def main(exes,report):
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
      out=t/(mode+str(bad));out.mkdir(mode=0o700);fd=os.open(out,os.O_RDONLY|os.O_DIRECTORY)
      try:
       with socket.create_connection(('127.0.0.1',port),timeout=3) as sock:
        sock.setblocking(True);p,_=P.launch(exes/'receipt-v3.elf',fd,mode,30,name='result',cookie=cookie,display=sock,preexec=deny(21) if bad else None)
       children.append(p);w=B.wait(lambda:d.windows()[0] if d.windows() else None);d.focus(w);d.ring(w,0)
       d.click_canvas(w,435,94);d.ring(w,1);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(out)
       d.resize(w,740,520);d.ring(w,7)
       d.click_canvas(w,435,154);d.ring(w,3);d.press(0xff0d,0xffe1)
       d.click_canvas(w,435,214);d.ring(w,5);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(out)
       d.click_canvas(w,80,302);d.ring(w,6);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(out)
       if mode=='summary':d.click_canvas(w,430,302)
       else:d.press(0xff1b)
       P.finish(p,5 if bad else 0)
       if bad:P.nofile(out)
       else:
        raw,want=expected(exes,out,mode,[(1,0,0),(1,10001,1),(0,0,0)])
        inspect(exes/'inspect-v3.elf',want,raw)
       B.wait(lambda:not d.windows())
       label=f'actual Xorg {mode} '+('denied export remains no receipt' if bad else 'exact mixed-action v3 receipt')
       rows.append(label);print(label,flush=True)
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
