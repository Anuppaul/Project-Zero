"""Actual private Xorg; revised external intake uses frozen native fd bridge."""
import os,pathlib,socket,subprocess as sp,sys,tempfile
import owner_desktop as f
ROOT=f.ROOT;R=f.R
sys.path.insert(0,str(ROOT/'r28x'))
from workflow import G,B
def child(s,d,mode):
 cookie=sys.stdin.buffer.read(17);assert len(cookie)==16
 with socket.socket(fileno=s) as sock:f.od.native_launch(sock,d,mode,cookie)
def main(report):
 rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 B.setup_loopback()
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp);cookie=os.urandom(16);num=next(i for i in range(97,200) if not pathlib.Path(f'/tmp/.X{i}-lock').exists());port=6000+num
  auth=t/'auth';auth.write_bytes(B.auth_record(cookie,num));auth.chmod(0o600)
  os.environ.update(DISPLAY=f'127.0.0.1:{num}',XAUTHORITY=str(auth))
  with (t/'server.out').open('wb') as log:
   server=sp.Popen(['Xorg',f':{num}','-config',str(B.R/'xorg.conf'),'-noreset','-nolisten','unix','-nolisten','local','-listen','tcp','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=log,stderr=log)
   children=[];d=None
   try:
    def ready():
     if server.poll() is not None:raise AssertionError((t/'server.out').read_text())
     try:socket.create_connection(('127.0.0.1',port),timeout=.2).close();return True
     except OSError:return False
    B.wait(ready)
    q=sp.run(['xauth','list',os.environ['DISPLAY']],capture_output=True,check=True,timeout=8)
    assert f.parse_xauth(q.stdout)==cookie;ok('actual private Xorg authority parsed from real xauth output')
    d=G.Display();d.press(0xffc9)
    for mode,kind in [('summary','mouse'),('summary','keyboard'),('profile','keyboard'),('summary','reported-mismatch')]:
     out=t/(mode+'-'+kind);out.mkdir(mode=0o700);fd=os.open(out,os.O_RDONLY|os.O_DIRECTORY)
     try:
      with socket.create_connection(('127.0.0.1',port),timeout=3) as sock:
       sock.settimeout(None)
       p=sp.Popen([sys.executable,'-B',__file__,'child',str(sock.fileno()),str(fd),mode],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(sock.fileno(),fd))
      children.append(p)
      p.stdin.write(cookie);p.stdin.close();p.stdin=None
      w=B.wait(lambda:d.windows()[0] if d.windows() else None);d.focus(w);d.ring(w,0)
      def click(x,y,i):d.click_canvas(w,x,y);d.ring(w,i)
      def enter(shift=False):d.press(0xff0d,0xffe1 if shift else None)
      def tab(n,reverse=False):
       for _ in range(n):d.press(0xff09,0xffe1 if reverse else None)
      if kind=='mouse':
       click(435,94,1);click(255,302,7);click(435,154,3);enter(True);click(435,214,5);click(255,302,7);click(80,302,6);click(255,302,7);d.click_canvas(w,430,302)
      elif kind=='keyboard':
       tab(1);d.ring(w,1);enter()
       tab(6);d.ring(w,7);enter()
       tab(4,True);d.ring(w,3);enter();enter(True)
       tab(2);d.ring(w,5);enter()
       tab(2);d.ring(w,7);enter()
       tab(1,True);d.ring(w,6);enter()
       tab(1);d.ring(w,7);enter()
       tab(1);d.ring(w,8);enter()
      else:
       # Reproduce report values reported by owner, not claim same input cause.
       click(255,302,7)
       for _ in range(5):click(435,154,3)
       click(255,302,7);click(255,302,7);d.click_canvas(w,430,302)
      a,b=p.communicate(timeout=15);assert (p.returncode,a,b)==(0,b'',b''),(p.returncode,a,b)
      o=f.inspect_receipt(fd,mode)
      if kind=='reported-mismatch':
       assert not o['expected_exact'] and o['actual_report']=={'rows':3,'first':[0,0,0],'last':[0,5,0],'min':[0,0,0],'max':[0,5,0]}
       ok('actual native wrong action values retained as valid integrity but exact-report FAIL')
      else:
       assert o['expected_exact'];ok('actual private Xorg '+mode+' '+kind+' exact native receipt')
      B.wait(lambda:not d.windows())
     finally:os.close(fd)
   finally:
    if d is not None:
     try:d.close(d.d)
     except Exception:pass
    for p in children:
     if p.poll() is None:p.kill();p.wait()
    if server.poll() is None:server.terminate();server.wait(timeout=5)
 (report/'xorg-tests.txt').write_text('\n'.join(rows)+'\n');print(len(rows),'actual private Xorg groups')
if __name__=='__main__':
 if sys.argv[1]=='child':child(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
 else:main(pathlib.Path(sys.argv[1]).resolve())
