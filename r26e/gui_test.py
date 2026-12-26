"""Actual Xorg dummy display interaction; ctypes calls only external test harness."""
import ctypes as C,fcntl,os,select,socket,struct,subprocess as sp,sys,time,tempfile,hashlib,random,zlib
from pathlib import Path
R=Path(__file__).resolve().parent
def setup_loopback():
 s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
 v=fcntl.ioctl(s,0x8913,struct.pack('16sh',b'lo',0)+bytes(22))
 fcntl.ioctl(s,0x8914,struct.pack('16sh',b'lo',struct.unpack_from('h',v,16)[0]|1)+bytes(22));s.close()
def wait(fn,secs=5):
 end=time.monotonic()+secs
 while time.monotonic()<end:
  v=fn()
  if v:return v
  time.sleep(.02)
 raise AssertionError('display/state deadline exceeded')
class Display:
 def __init__(self):
  self.x=C.CDLL('libX11.so.6');self.t=C.CDLL('libXtst.so.6')
  def fn(lib,name,rest,args):
   f=getattr(lib,name);f.restype=rest;f.argtypes=args;return f
  P=C.c_void_p;U=C.c_ulong;I=C.c_int;PI=C.POINTER(I);PU=C.POINTER(U)
  self.open=fn(self.x,'XOpenDisplay',P,[C.c_char_p]);self.close=fn(self.x,'XCloseDisplay',I,[P]);self.rootf=fn(self.x,'XDefaultRootWindow',U,[P])
  self.tree=fn(self.x,'XQueryTree',I,[P,U,PU,PU,C.POINTER(PU),C.POINTER(C.c_uint)])
  self.fetch=fn(self.x,'XFetchName',I,[P,U,C.POINTER(C.c_char_p)])
  self.free=fn(self.x,'XFree',I,[P]);self.sync=fn(self.x,'XSync',I,[P,I])
  self.geometry=fn(self.x,'XGetGeometry',I,[P,U,PU,PI,PI,C.POINTER(C.c_uint),C.POINTER(C.c_uint),C.POINTER(C.c_uint),C.POINTER(C.c_uint)])
  self.image=fn(self.x,'XGetImage',P,[P,U,I,I,C.c_uint,C.c_uint,U,I]);self.pixel=fn(self.x,'XGetPixel',U,[P,I,I]);self.destroy=fn(self.x,'XDestroyImage',I,[P])
  self.motion=fn(self.t,'XTestFakeMotionEvent',I,[P,I,I,I,U]);self.button=fn(self.t,'XTestFakeButtonEvent',I,[P,C.c_uint,I,U])
  self.clear=fn(self.x,'XClearArea',I,[P,U,I,I,C.c_uint,C.c_uint,I]);self.key=fn(self.t,'XTestFakeKeyEvent',I,[P,C.c_uint,I,U]);self.keycode=fn(self.x,'XKeysymToKeycode',C.c_uint,[P,U])
  self.d=wait(lambda:self.open(None));self.root=self.rootf(self.d)
 def windows(self):
  ro=C.c_ulong();pa=C.c_ulong();children=C.POINTER(C.c_ulong)();n=C.c_uint()
  assert self.tree(self.d,self.root,C.byref(ro),C.byref(pa),C.byref(children),C.byref(n))
  wins=[]
  try:
   for w in children[:n.value]:
    name=C.c_char_p()
    if self.fetch(self.d,w,C.byref(name)) and name:
     if name.value==b'Signal Panel':wins.append(w)
     self.free(C.cast(name,C.c_void_p))
   return wins
  finally:
   if children:self.free(children)
 def geom(self,w):
  root=C.c_ulong();x=C.c_int();y=C.c_int();vals=[C.c_uint() for _ in range(4)]
  assert self.geometry(self.d,w,C.byref(root),C.byref(x),C.byref(y),*[C.byref(a) for a in vals])
  return x.value,y.value,vals[0].value,vals[1].value
 def click(self,w,x,y,button=1):
  wx,wy,_,_=self.geom(w);assert self.motion(self.d,0,wx+x,wy+y,0) and self.button(self.d,button,1,0) and self.button(self.d,button,0,0);self.sync(self.d,0)
 def pixels(self,w,x,y,width,height):
  p=self.image(self.d,w,x,y,width,height,0xffffffff,2);assert p
  try:return hashlib.sha256(b''.join(struct.pack('<I',self.pixel(p,i,j)&0xffffffff) for j in range(height) for i in range(width))).digest()
  finally:self.destroy(p)
 def shift(self,on):assert self.key(self.d,self.keycode(self.d,0xffe1),int(on),0);self.sync(self.d,0)
 def screenshot(self,w,path):
  width,height=360,220;p=self.image(self.d,w,0,0,width,height,0xffffffff,2);assert p
  try:
   raw=bytearray()
   for y in range(height):
    raw.append(0)
    for x in range(width):
     c=self.pixel(p,x,y);raw.extend(((c>>16)&255,(c>>8)&255,c&255))
  finally:self.destroy(p)
  def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
  Path(path).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
 def redraw(self,w):self.clear(self.d,w,0,0,0,0,1);self.sync(self.d,0)
def auth_record(cookie,display):
 fields=[b'',str(display).encode(),b'MIT-MAGIC-COOKIE-1',cookie]
 return struct.pack('>H',65535)+b''.join(struct.pack('>H',len(f))+f for f in fields)
def launch(exe,port,cookie,stdout=sp.PIPE):
 sock=socket.create_connection(('127.0.0.1',port),timeout=3);sock.setblocking(True)
 # Grant only connected descriptor 3, preserve any existing FD 3 in test process.
 try:keep=os.dup(3)
 except OSError:keep=None
 os.dup2(sock.fileno(),3)
 exe=Path(exe).resolve();p=sp.Popen([str(exe),'fd'],stdin=sp.PIPE,stdout=stdout,stderr=sp.PIPE,pass_fds=(3,))
 if keep is None:
  if sock.fileno()!=3:os.close(3)
 else:os.dup2(keep,3);os.close(keep)
 sock.close()
 p.stdin.write(cookie);p.stdin.close();p.stdin=None
 return p

def main(exe,dest):
 rows=[]
 def ok(label):rows.append(label);print(label,flush=True)
 setup_loopback()
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);cookie=os.urandom(16);display=next(i for i in range(97,200) if not Path(f'/tmp/.X{i}-lock').exists());port=6000+display
  auth=t/'auth';auth.write_bytes(auth_record(cookie,display));auth.chmod(0o600)
  os.environ['DISPLAY']=f'127.0.0.1:{display}';os.environ['XAUTHORITY']=str(auth)
  with (t/'xorg.out').open('wb') as log:
   server=sp.Popen(['Xorg',f':{display}','-config',str(R/'xorg.conf'),'-noreset','-nolisten','unix','-nolisten','local','-listen','tcp','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=log,stderr=log)
   procs=[]
   try:
    def ready():
     if server.poll() is not None:raise AssertionError((t/'xorg.out').read_text()+(t/'xorg.log').read_text())
     try:s=socket.create_connection(('127.0.0.1',port),timeout=.2);s.close();return True
     except OSError:return False
    wait(ready);d=Display();ok('actual private authenticated Xorg dummy display')
    p=launch(exe,port,b'');procs.append(p);assert p.wait(timeout=5)==3 and not d.windows();ok('authorization rejection')
    p=launch(exe,port,cookie);procs.append(p)
    def seen():
     if p.poll() is not None:raise AssertionError(('app exited',p.returncode,p.stderr.read()))
     w=d.windows();return w[0] if w else None
    w=wait(seen);assert d.geom(w)[2:]==(360,220);time.sleep(.1);ok('mapped window')
    A=lambda:d.pixels(w,205,60,90,30)
    B=lambda:d.pixels(w,205,120,90,30)
    off=A();assert B()==off;d.click(w,200,55);on=wait(lambda:A()!=off and A());assert B()==off;ok('actual A pixels change, B unchanged')
    d.click(w,300,55);d.click(w,250,75,button=3);time.sleep(.1);assert A()==on and B()==off;ok('outside and nonleft ignored')
    d.click(w,299,154);wait(lambda:B()==on);assert A()==on;ok('actual B pixels change independently')
    d.redraw(w);wait(lambda:A()==on and B()==on);ok('expose redraw preserves both')
    d.screenshot(w,Path(dest).with_suffix('.png'))
    d.click(w,299,94);wait(lambda:A()==off);assert B()==on;ok('half-open bottom-right hit')
    d.click(w,119,206);assert p.wait(timeout=5)==0 and not p.stdout.read();wait(lambda:not d.windows());ok('close actual window')
    d.close(d.d)
   finally:
    for p in procs:
     if p.poll() is None:p.kill();p.wait()
    if server.poll() is None:server.terminate();server.wait(timeout=5)
 Path(dest).write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
