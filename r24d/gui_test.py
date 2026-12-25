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
     if name.value==b'Inventory Tally':wins.append(w)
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
  width,height=540,360;p=self.image(self.d,w,0,0,width,height,0xffffffff,2);assert p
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
 exe=Path(exe).resolve();p=sp.Popen(['chroot',exe.parent,'/'+exe.name,'fd'],stdin=sp.PIPE,stdout=stdout,stderr=sp.PIPE,pass_fds=(3,))
 if keep is None:
  if sock.fileno()!=3:os.close(3)
 else:os.dup2(keep,3);os.close(keep)
 sock.close()
 p.stdin.write(cookie);p.stdin.close();p.stdin=None
 return p
def export(d,w,p,want):
 d.click(w,255,302);assert select.select([p.stdout],[],[],4)[0],('export timeout',p.poll())
 data=p.stdout.read(21);assert data==want,(data,want,p.poll())
def row(a,b,c):return f'{a:06},{b:06},{c:06}\n'.encode()
def main(v1,v2,dest):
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
     if server.poll() is not None:raise AssertionError((t/'xorg.out').read_text())
     try:s=socket.create_connection(('127.0.0.1',port),timeout=.2);s.close();return True
     except OSError:return False
    wait(ready);d=Display();ok('actual private authenticated Xorg dummy display')
    # Wrong auth is rejected on real server; no output or window.
    p=launch(v1 if v2=='-' else v2,port,b'');procs.append(p);assert p.wait(timeout=5)==3 and p.stdout.read()==b'' and not d.windows();ok('real X11 authorization rejection')
    def app(exe):
     p=launch(exe,port,cookie);procs.append(p)
     def seen():
      if p.poll() is not None:raise AssertionError(('app exited',p.returncode,p.stderr.read()))
      w=d.windows();return w[0] if w else None
     w=wait(seen);assert d.geom(w)[2:]==(540,360);time.sleep(.1);return p,w
    p,w=app(v1);ok('v1 actual window mapped with title/geometry')
    # Three counters, reset defect observed before model-neutral repair outside GUI harness.
    d.click(w,435,214);export(d,w,p,row(0,0,1));d.click(w,80,300);export(d,w,p,row(0,0,1));ok('v1 real reset defect observed')
    d.click(w,430,300);assert p.wait(timeout=5)==0;wait(lambda:not d.windows());ok('v1 close actual window')
    if v2=='-':
     d.close(d.d);Path(dest).write_text('\n'.join(rows)+'\n');return
    p,w=app(v2);ok('v2 actual repaired window mapped')
    initial=d.pixels(w,325,80,75,30);assert len(initial)==32
    d.click(w,435,94);wait(lambda:d.pixels(w,325,80,75,30)!=initial);ok('actual rendered Received digit pixels change')
    export(d,w,p,row(1,0,0));ok('received increment/export')
    for i,(x,y) in enumerate([(435,154),(435,214),(435,214),(275,94),(275,94)]):d.click(w,x,y)
    export(d,w,p,row(0,1,2));ok('independent packed/rejected, decrement and zero clamp')
    d.click(w,275,154);d.click(w,275,214);export(d,w,p,row(0,0,1));ok('decrement each independent counter')
    d.click(w,20,20);d.click(w,435,214,button=3);export(d,w,p,row(0,0,1));ok('outside and right-button ignored')
    d.click(w,435,94);d.click(w,435,154);export(d,w,p,row(1,1,1));ok('all three distinct values before reset');time.sleep(.05);d.screenshot(w,Path(dest).with_suffix('.png'));ok('actual window screenshot captured')
    d.click(w,80,300);export(d,w,p,row(0,0,0));ok('v2 repaired reset clears all three')
    wait(lambda:d.pixels(w,325,80,75,30)==initial);ok('actual rendered reset matches initial digit pixels')
    d.click(w,435,154);snap=wait(lambda:d.pixels(w,325,140,75,30)!=d.pixels(w,325,80,75,30) and d.pixels(w,325,140,75,30))
    d.redraw(w);wait(lambda:d.pixels(w,325,140,75,30)==snap);export(d,w,p,row(0,1,0));ok('real Expose redraw preserves counter pixels/state')
    rng=random.Random(2404);state=[0,1,0]
    for batch in range(8):
     for _ in range(10):
      i=rng.randrange(3);delta=rng.choice((-1,1));d.click(w,435 if delta==1 else 275,94+60*i);state[i]=max(0,state[i]+delta)
     export(d,w,p,row(*state));ok(f'actual click sequence batch {batch} matches independent state oracle')
    d.click(w,80,300);d.shift(True)
    for _ in range(102):d.click(w,435,94)
    d.shift(False);export(d,w,p,row(999999,0,0));ok('real Shift-click bulk increment saturates maximum')
    d.shift(True)
    for _ in range(102):d.click(w,275,94)
    d.shift(False);export(d,w,p,row(0,0,0));ok('real Shift-click bulk decrement saturates zero')
    d.click(w,430,300);assert p.wait(timeout=5)==0 and p.stdout.read()==b'';wait(lambda:not d.windows());ok('close emits no implicit export and destroys window')
    # Output failure retains responsive window; /dev/full returns ENOSPC.
    with open('/dev/full','wb') as bad:
     p=launch(v2,port,cookie,bad);procs.append(p);w=wait(lambda:d.windows()[0] if d.windows() else None);time.sleep(.1);d.click(w,255,302);time.sleep(.1);assert p.poll() is None
     d.click(w,430,300);assert p.wait(timeout=5)==0;wait(lambda:not d.windows());ok('real failed export does not terminate GUI')
    d.close(d.d)
   finally:
    for p in procs:
     if p.poll() is None:p.kill();p.wait()
    server.terminate();server.wait(timeout=5)
 Path(dest).write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
