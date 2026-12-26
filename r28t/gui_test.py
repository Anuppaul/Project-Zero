"""Real authenticated Xorg resize/disconnect; external Xlib and XTest only."""
import ctypes as C,importlib.util,os,select,socket,subprocess as sp,sys,tempfile,time,struct
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen_focus',R.parent/'r28s/gui_test.py')
S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)
B=S.B;P=S.P;U=S.U;I=S.I
class Hints(C.Structure):
 _fields_=[('flags',C.c_long)]+[(n,I) for n in ('x','y','width','height','min_width','min_height','max_width','max_height','width_inc','height_inc','min_ax','min_ay','max_ax','max_ay','base_width','base_height','win_gravity')]
class Configure(C.Structure):
 _fields_=[('type',I),('serial',U),('send_event',I),('display',P),('event',U),('window',U),('x',I),('y',I),('width',I),('height',I),('border_width',I),('above',U),('override_redirect',I)]
class Event(C.Union):
 _fields_=[('configure',Configure),('pad',C.c_long*24)]
class Display(S.Display):
 def __init__(self):
  super().__init__()
  def bind(n,r,a):
   f=getattr(self.x,n);f.restype=r;f.argtypes=a;return f
  self.resizef=bind('XResizeWindow',I,[P,U,C.c_uint,C.c_uint])
  self.movef=bind('XMoveWindow',I,[P,U,I,I])
  self.gethints=bind('XGetWMNormalHints',I,[P,U,C.POINTER(Hints),C.POINTER(C.c_long)])
  self.killclient=bind('XKillClient',I,[P,U])
  self.sendconfig=bind('XSendEvent',I,[P,U,I,C.c_long,P])
 def resize(self,w,a,b):
  self.resizef(self.d,w,a,b);self.sync(self.d,0);B.wait(lambda:self.geom(w)[2:]==(a,b))
 def move(self,w,x,y):self.movef(self.d,w,x,y);self.sync(self.d,0);B.wait(lambda:self.geom(w)[:2]==(x,y))
 def offsets(self,w):
  a,b=self.geom(w)[2:];return (a-540)//2,(b-360)//2
 def canvas(self,w):
  x,y=self.offsets(w);return self.pixels(w,x,y,540,360)
 def rings(self,w):
  x0,y0=self.offsets(w)
  p=self.image(self.d,w,x0,y0,540,360,0xffffffff,2);assert p
  try:
   result=[]
   for i,(x,y,ww,hh) in enumerate(S.BOXES):
    q=[self.pixel(p,x-3,y+hh//2),self.pixel(p,x-2,y+hh//2)]
    if q==[self.black]*2:result.append(i)
    elif q!=[self.white]*2:return None
   return result
  finally:self.destroy(p)
 def click_canvas(self,w,x,y,button=1):
  a,b=self.offsets(w);self.click(w,x+a,y+b,button)
 def fake_configure(self,w,width,height):
  e=Event();e.configure.type=22;e.configure.event=w;e.configure.window=w;e.configure.width=width;e.configure.height=height
  assert self.sendconfig(self.d,w,0,1<<17,C.byref(e));self.sync(self.d,0)
 def png(self,w,path):
  import zlib
  width,height=self.geom(w)[2:];p=self.image(self.d,w,0,0,width,height,0xffffffff,2);assert p
  try:
   raw=bytearray()
   for y in range(height):
    raw.append(0)
    for x in range(width):
     c=self.pixel(p,x,y);raw.extend(((c>>16)&255,(c>>8)&255,c&255))
  finally:self.destroy(p)
  def chunk(k,b):return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b)&0xffffffff)
  Path(path).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
def main(exe,report,screenshot,smallshot):
 rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 def no_output(p):assert p.poll() is None and not select.select([p.stdout],[],[],.08)[0]
 B.setup_loopback()
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);cookie=os.urandom(16);num=next(i for i in range(97,200) if not Path(f'/tmp/.X{i}-lock').exists());port=6000+num
  auth=t/'auth';auth.write_bytes(B.auth_record(cookie,num));auth.chmod(0o600)
  os.environ.update(DISPLAY=f'127.0.0.1:{num}',XAUTHORITY=str(auth))
  with (t/'server.out').open('wb') as log:
   server=sp.Popen(['Xorg',f':{num}','-config',str(B.R/'xorg.conf'),'-noreset','-nolisten','unix','-nolisten','local','-listen','tcp','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=log,stderr=log)
   procs=[]
   try:
    def ready():
     if server.poll() is not None:raise AssertionError((t/'server.out').read_text())
     try:socket.create_connection(('127.0.0.1',port),timeout=.2).close();return True
     except OSError:return False
    B.wait(ready);d=Display();d.press(0xffc9);ok('private authenticated real Xorg resize lab')
    def app():
     p=B.launch(exe,port,cookie);procs.append(p)
     def seen():
      assert p.poll() is None,('unexpected exit',p.returncode,p.stderr.read() if p.poll() is not None else b'')
      ws=d.windows();return ws[0] if ws else None
     w=B.wait(seen);assert d.geom(w)[2:]==(540,360)
     d.focus(w);d.ring(w,0);return p,w
    def export(p,w,want,keyboard=False):
     if keyboard:d.press(0xff0d)
     else:d.click_canvas(w,255,302)
     assert select.select([p.stdout],[],[],4)[0],('export timeout',p.poll())
     got=p.stdout.read(21);assert got==B.row(*want),(got,want)
     no_output(p);d.ring(w,7)
    p,w=app();h=Hints();sup=C.c_long();assert d.gethints(d.d,w,C.byref(h),C.byref(sup)) and h.flags&16 and (h.min_width,h.min_height)==(540,360);ok('actual WM_NORMAL_HINTS minimum 540x360')
    d.click_canvas(w,435,94);d.ring(w,1);d.click_canvas(w,435,154);d.ring(w,3);d.click_canvas(w,435,214);d.ring(w,5);export(p,w,(1,1,1));baseline=d.canvas(w);ok('initial counter and focus pixels captured')
    # Hash entire translated canvas, not just an outline. Resize dimensions odd/even and asymmetric.
    for a,b in [(740,520),(741,521),(540,521),(741,360),(620,460),(540,360)]:
     d.resize(w,a,b);B.wait(lambda:d.canvas(w)==baseline);no_output(p);ok(f'canvas and focus translated exactly at {a}x{b}')
    d.resize(w,740,520);B.wait(lambda:d.canvas(w)==baseline)
    d.png(w,screenshot);ok('actual grown-window screenshot captured')
    d.click(w,435,94);no_output(p);B.wait(lambda:d.canvas(w)==baseline);ok('stale unshifted hitbox ignored')
    # Border half-open tested at translated left/top inclusivity and right/bottom exclusivity.
    d.click_canvas(w,460,94);d.click_canvas(w,435,112);no_output(p);B.wait(lambda:d.canvas(w)==baseline);ok('translated right and bottom boundaries excluded')
    d.click_canvas(w,410,76);d.ring(w,1);export(p,w,(2,1,1));ok('translated left and top boundaries included')
    d.click_canvas(w,435,154);d.ring(w,3);d.press(0x20);d.press(0xff09);d.ring(w,4);d.press(0xff09);d.ring(w,5);d.press(0xff0d,0xffe1);export(p,w,(2,3,10001));ok('resized pointer keyboard and bulk actions agree')
    saved=d.canvas(w)
    d.move(w,30,30);B.wait(lambda:d.canvas(w)==saved);no_output(p);ok('move-only configure preserves centered geometry and state')
    d.fake_configure(w,540,360);time.sleep(.1);assert d.canvas(w)==saved;no_output(p);ok('synthetic own-window ConfigureNotify cannot alter geometry')
    d.redraw(w);B.wait(lambda:d.canvas(w)==saved);ok('Expose redraw after resize is pixel exact')
    d.focus(d.root);d.ring(w,None);d.focus(w);d.ring(w,7);B.wait(lambda:d.canvas(w)==saved);ok('resized FocusOut/In preserves selected control')
    # A supported-to-unsupported resize clears old controls; same notice crop
    # is independently compared across both width-only and height-only cases.
    for a,b in [(500,360),(540,320),(320,200)]:
     d.resize(w,a,b)
     blank=d.pixels(w,0,60,100,30)
     B.wait(lambda:d.pixels(w,8,6,220,38)!=d.pixels(w,8,60,220,38))
     B.wait(lambda:d.pixels(w,0,60,100,30)==blank)
     # Entire remaining lower viewport is white; title/notice pixels not enough.
     pimg=d.image(d.d,w,0,50,a,b-50,0xffffffff,2);assert pimg
     try:assert all(d.pixel(pimg,x,y)==d.white for y in range(b-50) for x in range(a))
     finally:d.destroy(pimg)
     d.click(w,min(a-1,435),min(b-1,94));d.press(0xff09);d.press(0xff0d);d.press(0x20,0xffe1);no_output(p)
     ok(f'unsupported {a}x{b} suspends controls and retains process')
    d.png(w,smallshot);ok('actual undersized notice screenshot captured')
    d.resize(w,740,520);B.wait(lambda:d.canvas(w)==saved);d.ring(w,7);export(p,w,(2,3,10001),True);ok('restore after shrink preserves exact counters and focus')
    for a,b in [(541,361),(739,519),(540,360),(720,500),(321,201),(740,520)]:
     d.resize(w,a,b)
    B.wait(lambda:d.canvas(w)==saved);no_output(p);ok('rapid resize burst converges to final geometry')
    d.click_canvas(w,80,300);d.ring(w,6);export(p,w,(0,0,0));ok('translated Reset clears all counters')
    d.click_canvas(w,430,302);assert p.wait(timeout=5)==0 and p.stdout.read()==b'';B.wait(lambda:not d.windows());ok('translated Close exits without implicit CSV')
    p,w=app();d.resize(w,320,200);time.sleep(.1);d.press(0xff1b);assert p.wait(timeout=5)==0 and p.stdout.read()==b'';B.wait(lambda:not d.windows());ok('Escape still closes undersized window')
    p,w=app();d.resize(w,320,200);time.sleep(.1);d.wm(w,d.atom('WM_PROTOCOLS'),d.atom('WM_DELETE_WINDOW'));assert p.wait(timeout=5)==0 and p.stdout.read()==b'';B.wait(lambda:not d.windows());ok('WM close still works undersized')
    p,w=app();d.resize(w,740,520);d.ring(w,0);d.killclient(d.d,w);d.sync(d.d,0);assert p.wait(timeout=5)==3 and p.stdout.read()==b'' and not p.stderr.read();B.wait(lambda:not d.windows());ok('actual XKillClient disconnect exits 3 without CSV or SIGPIPE')
    p,w=app();d.resize(w,740,520);d.ring(w,0);d.close(d.d);server.terminate();server.wait(timeout=5);assert p.wait(timeout=5)==3 and p.stdout.read()==b'' and not p.stderr.read();ok('actual Xorg shutdown disconnect exits 3 without CSV')
   finally:
    for p in procs:
     if p.poll() is None:p.kill();p.wait()
    if server.poll() is None:server.terminate();server.wait(timeout=5)
 Path(report).write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
