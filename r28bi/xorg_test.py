"""Actual private Xorg interactive desktop-to-native recovery session."""
if not __debug__:raise RuntimeError('Assertions required')
import os,socket,subprocess as sp,sys,tempfile
from pathlib import Path
from test import H,P,AJ,AK,AN,PIN,spawn,finish,check,Fault
T=H.T;G,B=T.G,T.B
def main(exe,report):
 B.setup_loopback();rows=[]
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);cookie=os.urandom(16);num=next(i for i in range(97,200) if not Path(f'/tmp/.X{i}-lock').exists());port=6000+num
  auth=t/'auth';auth.write_bytes(B.auth_record(cookie,num));auth.chmod(0o600)
  os.environ.update(DISPLAY=f'127.0.0.1:{num}',XAUTHORITY=str(auth))
  with (t/'server.out').open('wb') as log:
   server=sp.Popen(['Xorg',f':{num}','-config',str(B.R/'xorg.conf'),'-noreset','-nolisten','unix','-nolisten','local','-listen','tcp','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=log,stderr=log)
   d=None;children=[];images=tuple(os.open(q,os.O_RDONLY|os.O_NOATIME) for q in PIN)
   try:
    def ready():
     if server.poll() is not None:raise AssertionError((t/'server.out').read_text())
     try:socket.create_connection(('127.0.0.1',port),timeout=.2).close();return True
     except OSError:return False
    B.wait(ready);d=G.Display();d.press(0xffc9)
    for mode in ('summary','profile'):
     for bad in (False,True):
      base=t/(mode+str(bad));base.mkdir(mode=0o700);dest,authdir,fd,afd=AK.dirs(base)
      events=base/'events';pub=base/'published'
      for q in (events,pub):q.mkdir(mode=0o700)
      ofd,pfd=[os.open(q,os.O_RDONLY|os.O_DIRECTORY) for q in (events,pub)]
      fds=(fd,afd,ofd,pfd);args=[mode,'bundle','event','final','30'];fault=Fault() if bad else None
      try:
       with socket.create_connection(('127.0.0.1',port),timeout=3) as sock:
        sock.setblocking(True)
        p,_=spawn(exe,args,fds,images,cookie=cookie,display=sock,preexec=fault.setup if fault else None,extra=(fault.b.fileno(),) if fault else ())
       children.append(p)
       if fault:fault.attach()
       w=B.wait(lambda:d.windows()[0] if d.windows() else None);d.focus(w);d.ring(w,0)
       AN.probe(dest,blocked=True);AN.probe(authdir,blocked=True)
       assert not list(events.iterdir()) and not list(pub.iterdir())
       d.click_canvas(w,435,94);d.ring(w,1);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest);P.nofile(authdir)
       d.resize(w,740,520);d.ring(w,7)
       d.click_canvas(w,435,154);d.ring(w,3);d.press(0xff0d,0xffe1)
       d.click_canvas(w,435,214);d.ring(w,5);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest);P.nofile(authdir)
       d.click_canvas(w,80,302);d.ring(w,6);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest);P.nofile(authdir)
       if mode=='summary':d.click_canvas(w,430,302)
       else:d.press(0xff1b)
       out=finish(p,10 if bad else 0,fault)
       check(fds,dest,authdir,events,pub,args,out,[(1,0,0),(1,10001,1),(0,0,0)],initial=8 if bad else 0)
       AN.probe(dest);AN.probe(authdir);B.wait(lambda:not d.windows())
       label=f'actual Xorg {mode} '+('post-link uncertainty preserved in native session report with successful recovery' if bad else 'interactive leased publication and automatic native recovery evidence')
       rows.append(label);print(label,flush=True)
      finally:
       if fault:fault.close()
       for f in fds:os.close(f)
    # Actual X server rejects a wrong authority cookie; no recovery or files.
    base=t/'wrong-cookie';base.mkdir(mode=0o700);dest,authdir,fd,afd=AK.dirs(base)
    events=base/'events';pub=base/'published'
    for q in (events,pub):q.mkdir(mode=0o700)
    ofd,pfd=[os.open(q,os.O_RDONLY|os.O_DIRECTORY) for q in (events,pub)]
    fds=(fd,afd,ofd,pfd)
    try:
     with socket.create_connection(('127.0.0.1',port),timeout=3) as sock:
      sock.setblocking(True);p,_=spawn(exe,['summary','bundle','event','final','10'],fds,images,cookie=bytes([cookie[0]^1])+cookie[1:],display=sock)
     children.append(p);finish(p,5)
     assert not any(list(q.iterdir()) for q in (dest,authdir,events,pub)) and not d.windows()
     label='actual Xorg wrong cookie refuses desktop and recovery without evidence';rows.append(label);print(label,flush=True)
    finally:
     for f in fds:os.close(f)
   finally:
    for f in images:os.close(f)
    if d is not None:
     try:d.close(d.d)
     except Exception:pass
    for p in children:
     if p.poll() is None:p.kill();p.wait()
    if server.poll() is None:server.terminate();server.wait(timeout=5)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
