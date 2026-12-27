"""Actual private Xorg same-session raw CSV, receipt and replay bundle."""
if not __debug__:raise RuntimeError('Assertions required')
import os,socket,subprocess as sp,sys,tempfile
from pathlib import Path
from test import H,P,AI,AJ,AK,AN,BD,PIN,output,verify
intent=BD.intent
def outcome(exe,fd,afd,ofd,n,tok,events,label,code=0,historical=0):
 p=events.with_name('supervised');p.mkdir(mode=0o700,exist_ok=True)
 pfd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
 im=tuple(os.open(q,os.O_RDONLY|os.O_NOATIME) for q in PIN)
 try:
  args=[n,tok,label,label,'10'];fds=(fd,afd,ofd,pfd)
  out=output(exe,fds,im,[n,label,label,'10'],code)
  if code==0:verify(fds,args,events,p,out,code,historical)
  else:assert not list(events.iterdir()) and not list(p.iterdir())
 finally:
  for q in (*im,pfd):os.close(q)
probe=AN.probe
launch,validate,dirs=AK.launch,AK.validate,AK.dirs
T,AG=H.T,H.AG
G,B=T.G,T.B
def main(pub,exe,report):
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
       sock.setblocking(True);base=t/(mode+str(bad));base.mkdir(mode=0o700);dest,authdir,fd,afd=dirs(base)
       try:p,_=launch(pub,fd,afd,mode,cookie=cookie,display=sock,preexec=AI.reject(74,16,4) if bad else None)
       finally:os.close(fd);os.close(afd)
      children.append(p);w=B.wait(lambda:d.windows()[0] if d.windows() else None);d.focus(w);d.ring(w,0)
      out=base/"events";out.mkdir(mode=0o700);ofd=os.open(out,os.O_RDONLY|os.O_DIRECTORY)
      fd=os.open(dest,os.O_RDONLY|os.O_DIRECTORY);afd=os.open(authdir,os.O_RDONLY|os.O_DIRECTORY)
      try:outcome(exe,fd,afd,ofd,"bundle","0"*64,out,"busy",5,12);probe(dest,blocked=True);probe(authdir,blocked=True)
      finally:os.close(fd);os.close(afd)
      d.click_canvas(w,435,94);d.ring(w,1);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest);P.nofile(authdir)
      d.resize(w,740,520);d.ring(w,7)
      d.click_canvas(w,435,154);d.ring(w,3);d.press(0xff0d,0xffe1)
      d.click_canvas(w,435,214);d.ring(w,5);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest);P.nofile(authdir)
      d.click_canvas(w,80,302);d.ring(w,6);d.click_canvas(w,255,302);d.ring(w,7);P.nofile(dest);P.nofile(authdir)
      if mode=='summary':d.click_canvas(w,430,302)
      else:d.press(0xff1b)
      snaps=[(1,0,0),(1,10001,1),(0,0,0)];P.finish(p,8 if bad else 0)
      q=dest/'bundle';r=authdir/'bundle';raw=H.expected(snaps,mode);proof=AK.record(dest,'bundle',raw);rb=r.stat();assert r.read_bytes()==proof
      assert q.read_bytes()==raw
      fd=os.open(dest,os.O_RDONLY|os.O_DIRECTORY);afd=os.open(authdir,os.O_RDONLY|os.O_DIRECTORY)
      try:tok=intent(fd,afd,dest,authdir,'bundle');outcome(exe,fd,afd,ofd,'bundle',tok,out,'final');AJ.same(r,proof,rb);assert q.read_bytes()==raw;probe(dest);probe(authdir)
      finally:os.close(fd);os.close(afd);os.close(ofd)
      B.wait(lambda:not d.windows())
      label=f'actual Xorg {mode} '+('uncertain publication recovered stored envelope outcome through native intent dispatch and both evidence tiers' if bad else 'active lease blocks dispatch and success stored resync outcomes through native intent dispatch and both evidence tiers')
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
