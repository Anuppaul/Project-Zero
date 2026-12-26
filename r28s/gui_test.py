"""External acceptance on an isolated real Xorg server, using XTest and Xlib."""
import ctypes as C,importlib.util,os,select,socket,subprocess as sp,sys,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen_gui',R.parent/'r24d/gui_test.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
P=C.c_void_p;U=C.c_ulong;I=C.c_int
class Data(C.Union):
 _fields_=[('b',C.c_char*20),('s',C.c_short*10),('l',C.c_long*5)]
class Client(C.Structure):
 _fields_=[('type',I),('serial',U),('send_event',I),('display',P),('window',U),('message_type',U),('format',I),('data',Data)]
class Event(C.Union):
 _fields_=[('client',Client),('pad',C.c_long*24)]
BOXES=[(x,y,50,36) for y in (76,136,196) for x in (250,410)]+[(25,280,125,44),(195,280,135,44),(380,280,135,44)]
class Display(B.Display):
 def __init__(self):
  super().__init__()
  def bind(n,r,a):
   f=getattr(self.x,n);f.restype=r;f.argtypes=a;return f
  self.focusf=bind('XSetInputFocus',I,[P,U,I,U])
  self.atomf=bind('XInternAtom',U,[P,C.c_char_p,I])
  self.protocols=bind('XGetWMProtocols',I,[P,U,C.POINTER(C.POINTER(U)),C.POINTER(I)])
  self.send=bind('XSendEvent',I,[P,U,I,C.c_long,C.POINTER(Event)])
  self.getmap=bind('XGetKeyboardMapping',C.POINTER(U),[P,C.c_uint,I,C.POINTER(I)])
  self.changemap=bind('XChangeKeyboardMapping',I,[P,I,I,C.POINTER(U),I])
  self.destroywin=bind('XDestroyWindow',I,[P,U])
  self.black=bind('XBlackPixel',U,[P,I])(self.d,0)
  self.white=bind('XWhitePixel',U,[P,I])(self.d,0)
 def atom(self,n):return self.atomf(self.d,n.encode(),0)
 def focus(self,w):self.focusf(self.d,w,2,0);self.sync(self.d,0)
 def presscode(self,k):
  assert k and self.key(self.d,k,1,0) and self.key(self.d,k,0,0);self.sync(self.d,0)
 def press(self,sym,modifier=None):
  k=self.keycode(self.d,sym);m=self.keycode(self.d,modifier) if modifier else 0
  if modifier:assert m and self.key(self.d,m,1,0)
  self.presscode(k)
  if modifier:assert self.key(self.d,m,0,0);self.sync(self.d,0)
 def rings(self,w):
  p=self.image(self.d,w,0,0,540,360,0xffffffff,2);assert p
  try:
   result=[]
   for i,(x,y,ww,hh) in enumerate(BOXES):
    q=[self.pixel(p,x-3,y+hh//2),self.pixel(p,x-2,y+hh//2)]
    if q==[self.black]*2:result.append(i)
    elif q!=[self.white]*2:return None
   return result
  finally:self.destroy(p)
 def ring(self,w,i):B.wait(lambda:self.rings(w)==([] if i is None else [i]))
 def wm(self,w,typ,atom,fmt=32,reported=None):
  e=Event();e.client.type=33;e.client.window=w if reported is None else reported
  e.client.message_type=typ;e.client.format=fmt;e.client.data.l[0]=atom
  assert self.send(self.d,w,0,0,C.byref(e));self.sync(self.d,0)

def main(exe,report,screenshot):
 rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 def no_output(p):assert not select.select([p.stdout],[],[],.06)[0]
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
    B.wait(ready);d=Display();d.press(0xffc9);ok('private authenticated Xorg and XTest')
    p=B.launch(exe,port,b'');procs.append(p);assert p.wait(timeout=5)==3 and p.stdout.read()==b'' and not d.windows();ok('missing cookie rejected by actual display')
    p=B.launch(exe,port,os.urandom(16));procs.append(p);assert p.wait(timeout=5)==3 and p.stdout.read()==b'' and not d.windows();ok('wrong cookie rejected by actual display')
    def app(stdout=sp.PIPE):
     p=B.launch(exe,port,cookie,stdout);procs.append(p)
     def seen():
      assert p.poll() is None,('unexpected exit',p.returncode,p.stderr.read() if p.poll() is not None else b'')
      ws=d.windows();return ws[0] if ws else None
     w=B.wait(seen);assert d.geom(w)[2:]==(540,360)
     d.focus(w);d.ring(w,0);return p,w
    p,w=app();ok('native v3 mapped and initial focus rendered')
    protocols=d.atom('WM_PROTOCOLS');delete=d.atom('WM_DELETE_WINDOW');ptr=C.POINTER(U)();n=I()
    assert d.protocols(d.d,w,C.byref(ptr),C.byref(n)) and list(ptr[:n.value])==[delete];d.free(ptr);ok('WM_PROTOCOLS property advertises WM_DELETE_WINDOW')
    for i in range(1,10):d.press(0xff09);d.ring(w,i%9);ok(f'Tab focus stop {i%9}')
    for i in range(1,10):d.press(0xff09,0xffe1);d.ring(w,(-i)%9);ok(f'Shift-Tab focus stop {(-i)%9}')
    no_output(p);ok('focus traversal emits no implicit CSV')
    d.press(0xff09);d.ring(w,1);d.focus(d.root);d.ring(w,None);d.press(0xff0d);d.focus(w);d.ring(w,1);ok('focus loss hides ring and regain preserves logical selection')
    def export(want,keyboard=True):
     if keyboard:
      d.press(0xff0d)
     else:d.click(w,255,302)
     assert select.select([p.stdout],[],[],4)[0],('export timeout',p.poll())
     assert (got:=p.stdout.read(21))==B.row(*want),(got,want);no_output(p)
    def goto(i):
     for _ in range(9):
      current=B.wait(lambda: a if (a:=d.rings(w)) is not None and len(a)==1 else None)
      if current==[i]:return
      assert current is not None and len(current)==1,current
      d.press(0xff09);d.ring(w,(current[0]+1)%9)
     raise AssertionError('focus target not reached')
    goto(7);export((0,0,0));ok('unfocused Enter did not mutate counters')
    goto(1);d.press(0xff0d);goto(3);d.press(0x20);goto(5);d.press(0xff8d);goto(7);export((1,1,1));ok('Enter Space KP_Enter activate independent counters')
    goto(0);d.press(0x20);goto(2);d.press(0xff0d);goto(4);d.press(0x20);goto(7);export((0,0,0));ok('keyboard decrement independent counters')
    goto(0);d.press(0xff0d);goto(1);d.press(0xff0d,0xffe3);d.press(0x20,0xffe9);d.press(0xffbe);goto(7);export((0,0,0));ok('zero clamp Ctrl Alt and unknown key ignored')
    goto(1);d.press(0xff0d,0xffe1);goto(3);d.press(0x20,0xffe1);goto(7);export((10000,10000,0));ok('Shift keyboard bulk increments')
    goto(1)
    for _ in range(102):d.press(0xff0d,0xffe1)
    goto(7);export((999999,10000,0));ok('keyboard upper saturation')
    goto(0)
    for _ in range(102):d.press(0xff0d,0xffe1)
    goto(7);export((0,10000,0));ok('keyboard lower saturation')
    d.click(w,435,214);d.ring(w,5);d.press(0x20);goto(7);export((0,10000,2));ok('pointer selects focus and mixed input preserves state')
    B.wait(lambda:d.rings(w)==[7]);d.screenshot(w,screenshot);ok('actual focus screenshot captured')
    goto(6);d.press(0x20);goto(7);export((0,0,0));ok('keyboard reset all')
    d.redraw(w);d.ring(w,7);ok('Expose preserves visible focus')
    k=d.keycode(d.d,0xffc9);assert k
    width=I();oldp=d.getmap(d.d,k,1,C.byref(width));assert oldp and width.value>0
    original=list(oldp[:width.value]);d.free(oldp)
    try:
     arr=(U*width.value)(0xff09,*([0]*(width.value-1)))
     d.changemap(d.d,k,width.value,arr,1);d.sync(d.d,0);time.sleep(.25)
     d.presscode(k);d.ring(w,8);ok('live MappingNotify refresh uses remapped keycode')
    finally:
     d.changemap(d.d,k,width.value,(U*width.value)(*original),1);d.sync(d.d,0);time.sleep(.25)
    d.presscode(k);d.ring(w,8);d.press(0xff09);d.ring(w,0);ok('restored mapping and ordinary navigation')
    for typ,atom,fmt,reported,label in [(protocols,delete,8,None,'wrong format'),(d.atom('PZ_UNKNOWN_TYPE'),delete,32,None,'wrong type'),(protocols,d.atom('PZ_UNKNOWN_ATOM'),32,None,'wrong atom'),(protocols,delete,32,d.root,'wrong window')]:
     d.wm(w,typ,atom,fmt,reported);time.sleep(.05);assert p.poll() is None;d.ring(w,0);ok('ClientMessage ignored: '+label)
    d.wm(w,protocols,delete);assert p.wait(timeout=5)==0 and p.stdout.read()==b'';B.wait(lambda:not d.windows());ok('standard WM_DELETE_WINDOW exits without CSV')
    p,w=app();d.press(0xff1b);assert p.wait(timeout=5)==0 and p.stdout.read()==b'';B.wait(lambda:not d.windows());ok('Escape closes without CSV')
    p,w=app();goto(8);d.press(0x20);assert p.wait(timeout=5)==0 and p.stdout.read()==b'';B.wait(lambda:not d.windows());ok('keyboard Close control exits without CSV')
    p,w=app();d.destroywin(d.d,w);d.sync(d.d,0);assert p.wait(timeout=5)==0 and p.stdout.read()==b'';B.wait(lambda:not d.windows());ok('DestroyNotify exits without CSV')
    with open('/dev/full','wb') as bad:
     p,w=app(bad);initial=d.pixels(w,25,330,320,23);goto(7);d.press(0xff0d)
     B.wait(lambda:d.pixels(w,25,330,320,23)!=initial);assert p.poll() is None;goto(8);d.press(0xff0d);assert p.wait(timeout=5)==0;B.wait(lambda:not d.windows());ok('failed keyboard export changes visible status and GUI stays responsive')
    d.close(d.d)
   finally:
    for p in procs:
     if p.poll() is None:p.kill();p.wait()
    server.terminate();server.wait(timeout=5)
 Path(report).write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
