"""External real authenticated filesystem Unix Xorg lab; no runtime Xlib in ELF."""
import ctypes as C,errno,importlib.util,os,select,socket,stat,subprocess as sp,sys,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen_geometry',R.parent/'r28t/gui_test.py')
T=importlib.util.module_from_spec(spec);spec.loader.exec_module(T)
B=T.B;D=T.Display
def invoke(exe,path,cookie,fragment=False):
 p=sp.Popen(['chroot',str(exe.parent),'/'+exe.name,path],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,close_fds=True,env={'PATH':'/usr/bin:/bin'})
 try:
  if fragment:
   for i in range(0,len(cookie),3):p.stdin.write(cookie[i:i+3]);p.stdin.flush();time.sleep(.01)
  else:p.stdin.write(cookie)
  p.stdin.close()
 except BrokenPipeError:
  try:p.stdin.close()
  except BrokenPipeError:pass
 p.stdin=None;return p
def mount(*args):sp.run(['mount',*map(str,args)],check=True,capture_output=True)
def main(old,new,report,screenshot,outer_mnt):
 assert old.parent==new.parent
 try:
  probe=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);probe.close()
 except PermissionError as e:
  report.write_text(f'BLOCKED: AF_UNIX socket creation errno {e.errno}\n')
  print(report.read_text(),end='',flush=True);return 3
 rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 def no_output(p):assert p.poll() is None and not select.select([p.stdout],[],[],.08)[0]
 # Private mount namespace is mandatory; cannot touch host /tmp.
 assert os.readlink('/proc/self/ns/mnt')!=outer_mnt,'private mount namespace required'
 B.setup_loopback()
 mount('--make-rprivate','/')
 mount('-t','tmpfs','-o','mode=1777,size=24m','tmpfs','/tmp')
 sdir=Path('/tmp/.X11-unix');sdir.mkdir();sdir.chmod(0o1777)
 jail=new.parent;target=jail/'display';target.mkdir(mode=0o755);mount('--bind',sdir,target)
 with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
  t=Path(tmp);cookie=os.urandom(16);num=197;path=f'/display/X{num}'
  auth=t/'auth';auth.write_bytes(B.auth_record(cookie,num));auth.chmod(0o600)
  os.environ.update(DISPLAY=f':{num}',XAUTHORITY=str(auth))
  with (t/'server.out').open('wb') as log:
   server=sp.Popen(['Xorg',f':{num}','-config',str(B.R/'xorg.conf'),'-noreset','-nolisten','tcp','-listen','unix','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=log,stderr=log)
   procs=[]
   try:
    def ready():
     if server.poll() is not None:raise AssertionError((t/'server.out').read_text())
     try:s=socket.socket(socket.AF_UNIX);s.settimeout(.2);s.connect(str(sdir/f'X{num}'));s.close();return True
     except OSError:return False
    B.wait(ready);assert stat.S_ISSOCK((target/f'X{num}').stat().st_mode)
    d=D();d.press(0xffc9)
    # Private server only: ensure no implicit host-based authorization.
    def bind(n,r,a):
     f=getattr(d.x,n);f.restype=r;f.argtypes=a;return f
    n=C.c_int();enabled=C.c_int()
    hosts=bind('XListHosts',C.c_void_p,[C.c_void_p,C.POINTER(C.c_int),C.POINTER(C.c_int)])(d.d,C.byref(n),C.byref(enabled))
    if n.value:
     assert hosts
     bind('XRemoveHosts',C.c_int,[C.c_void_p,C.c_void_p,C.c_int])(d.d,hosts,n.value)
    if hosts:d.free(hosts)
    bind('XEnableAccessControl',C.c_int,[C.c_void_p])(d.d);d.sync(d.d,0)
    ok('private mount user network namespaces actual Xorg filesystem socket')
    # Verify no TCP X11 listener in this network namespace.
    probe=socket.socket();probe.settimeout(.2)
    try:assert probe.connect_ex(('127.0.0.1',6000+num))==errno.ECONNREFUSED
    finally:probe.close()
    ok('Xorg TCP transport disabled')
    def app(exe=new,pth=path,fragment=False):
     p=invoke(exe,pth,cookie,fragment);procs.append(p)
     def seen():
      assert p.poll() is None,('unexpected exit',p.returncode,p.stderr.read() if p.poll() is not None else b'')
      ws=d.windows();return ws[0] if ws else None
     w=B.wait(seen);assert d.geom(w)[2:]==(540,360)
     d.focus(w);d.ring(w,0);return p,w
    def exit_ok(p,w):
     d.wm(w,d.atom('WM_PROTOCOLS'),d.atom('WM_DELETE_WINDOW'));assert p.wait(timeout=5)==0 and p.stdout.read()==b'' and not p.stderr.read();B.wait(lambda:not d.windows())
    def export(p,w,want,keyboard=False):
     if keyboard:d.press(0xff0d)
     else:d.click_canvas(w,255,302)
     assert select.select([p.stdout],[],[],4)[0]
     got=p.stdout.read(21);assert got==B.row(*want),(got,want)
     no_output(p);d.ring(w,7)
    p,w=app(old);exit_ok(p,w);ok('frozen v4 real absolute local path baseline')
    for label,secret in [('empty cookie',b''),('wrong cookie',bytes(x^0xff for x in cookie))]:
     p=invoke(new,path,secret);procs.append(p)
     assert p.wait(timeout=5)==3 and p.stdout.read()==b'' and not p.stderr.read() and not d.windows(),(label,p.returncode)
     ok('actual local Xorg rejects '+label)
    p,w=app(fragment=True);ok('fragmented correct cookie on direct filesystem path accepted')
    # Native process has no inherited display fd; inspect external /proc only.
    # Path connection creates one owned socket with CLOEXEC. Native chroot has no procfs.
    pdirs=Path(f'/proc/{p.pid}/fd');fds=[(x.name,os.readlink(x)) for x in pdirs.iterdir()]
    owned=[k for k,v in fds if v.startswith('socket:[')]
    assert len(owned)==1 and int(owned[0])>=3
    info=Path(f'/proc/{p.pid}/fdinfo/{owned[0]}').read_text()
    flags=int(next(s.split()[1] for s in info.splitlines() if s.startswith('flags:')),8)
    assert flags&os.O_CLOEXEC;ok('direct path owns exactly one CLOEXEC display socket')
    d.click_canvas(w,435,94);d.ring(w,1);d.press(0x20,0xffe1);d.press(0xff09);d.ring(w,2);d.press(0xff09);d.ring(w,3);d.press(0xff0d);export(p,w,(10001,1,0));ok('actual local mouse keyboard and explicit CSV')
    baseline=d.canvas(w);d.resize(w,741,521);B.wait(lambda:d.canvas(w)==baseline);ok('centered local-path resize exact canvas')
    d.resize(w,320,200);time.sleep(.12);d.press(0xff0d);no_output(p);d.resize(w,741,521);B.wait(lambda:d.canvas(w)==baseline);export(p,w,(10001,1,0),True);ok('local shrink restore preserves logical state')
    d.png(w,screenshot);ok('actual local-path window screenshot')
    exit_ok(p,w);ok('standard WM close via actual local socket no implicit export')
    # Boundary alias goes through the actual kernel pathname resolution and Xorg.
    alias='/'+'a'*106
    (jail/alias[1:]).symlink_to(path)
    p,w=app(pth=alias);exit_ok(p,w);ok('107-byte absolute pathname accepted via real Xorg alias')
    for label,pth,code in [('108-byte pathname','/'+'a'*107,1),('relative pathname','display/X197',1),('empty selector','',1),('missing pathname','/display/nonexistent',3),('directory pathname','/display',3),('regular-file pathname','/'+new.name,3),('dangling symlink','/dangling',3)]:
     if label=='dangling symlink':(jail/'dangling').symlink_to('/missing')
     p=invoke(new,pth,cookie);procs.append(p)
     assert p.wait(timeout=5)==code and p.stdout.read()==b'' and not p.stderr.read() and not d.windows(),label
     ok('native direct path refusal '+label)
    p,w=app();d.killclient(d.d,w);d.sync(d.d,0);assert p.wait(timeout=5)==3 and p.stdout.read()==b'' and not p.stderr.read();B.wait(lambda:not d.windows());ok('real local Xorg client disconnect exits 3')
    p,w=app();d.close(d.d);server.terminate();server.wait(timeout=5);assert p.wait(timeout=5)==3 and p.stdout.read()==b'' and not p.stderr.read();ok('real local Xorg shutdown exits 3')
    p=invoke(new,path,cookie);procs.append(p);assert p.wait(timeout=5)==3 and p.stdout.read()==b'' and not p.stderr.read();ok('local path refused after server shutdown')
   finally:
    for p in procs:
     if p.poll() is None:p.kill();p.wait()
    if server.poll() is None:server.terminate();server.wait(timeout=5)
 sp.run(['umount',str(target)],check=True);target.rmdir()
 for n in ('a'*106,'dangling'):(jail/n).unlink(missing_ok=True)
 Path(report).write_text('\n'.join(rows)+'\n');return 0
if __name__=='__main__':raise SystemExit(main(*map(lambda s:Path(s).resolve(),sys.argv[1:5]),sys.argv[5]))
