"""Actual private Xorg, native X11 editor and independent GTK clipboard peer."""
from pathlib import Path
import ctypes as C,subprocess as sp,sys,time,os,struct
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'r30q'))
import test_desktop as desktop
sys.path[:0]=[str(ROOT/'r30t'),str(ROOT/'r30v')]
from test_display import state,expect
from test_text import Mixed
from layout_oracle import oracle as line_oracle
from test_viewport import oracle as pixel_oracle
desktop.TITLE=b'Project Zero Native X11'
def exercise(exe,preview):
 import gi
 gi.require_version('Gtk','3.0');gi.require_version('Gdk','3.0')
 from gi.repository import Gtk,Gdk,GLib
 os.environ['XMODIFIERS']='@im=none'
 d=desktop.Display();x=d.x
 x.XSetInputFocus.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_ulong]
 x.XInternAtom.argtypes=[C.c_void_p,C.c_char_p,C.c_int];x.XInternAtom.restype=C.c_ulong
 x.XGetSelectionOwner.argtypes=[C.c_void_p,C.c_ulong];x.XGetSelectionOwner.restype=C.c_ulong
 x.XResizeWindow.argtypes=[C.c_void_p,C.c_ulong,C.c_uint,C.c_uint]
 x.XMoveWindow.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int]
 atom=x.XInternAtom(d.d,b'CLIPBOARD',0)
 cb=Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD);disp=Gdk.Display.get_default();ctx=GLib.MainContext.default()
 p=sp.Popen([exe],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE);steps=[]
 def alive():
  assert p.poll() is None,('native exit',p.returncode,p.communicate() if p.poll() is not None else None);return True
 def pump(sec=.12):
  t=time.monotonic()+sec
  while time.monotonic()<t:
   alive()
   while ctx.pending():ctx.iteration(False)
   time.sleep(.002)
 def ok(s):steps.append(s);print('PASS',s,flush=True)
 def key(k,ctrl=False,shift=False,pump_after=True):
  seq=([Gdk.KEY_Control_L] if ctrl else [])+([Gdk.KEY_Shift_L] if shift else [])+[ord(k) if isinstance(k,str) else k]
  for mode,syms in ((1,seq),(0,list(reversed(seq)))):
   for s in syms:
    code=d.keycode(d.d,s);assert code and d.key(d.d,code,mode,0)
  d.sync(d.d,0)
  if pump_after:pump()
 def paste(s):
  cb.set_text(s,-1);disp.sync();pump(.04);key('v',True);pump(.2)
 def copy(s,all_text=False,cut=False):
  if all_text:key('a',True)
  cb.set_text('other owner',-1);disp.sync();pump(.04);owner=x.XGetSelectionOwner(d.d,atom)
  key('x' if cut else 'c',True);assert x.XGetSelectionOwner(d.d,atom)==w,(owner,x.XGetSelectionOwner(d.d,atom),w)
  got=[];cb.request_text(lambda _cb,text,data:got.append(text),None)
  t=time.monotonic()+3
  while not got and time.monotonic()<t:pump(.02)
  assert got==[s],(got,s)
 def frame():
  assert x.XMoveWindow(d.d,w,0,0);d.sync(d.d,0);pump()
  x0,y0,ww,hh=d.geom(w);assert (x0,y0)==(0,0)
  im=Gdk.pixbuf_get_from_window(Gdk.get_default_root_window(),0,0,ww,hh);assert im
  return im
 def exact(s,c=None,a=None,scroll=None):
  n=len(s.encode());c=n if c is None else c;a=c if a is None else a
  im=frame();ww,hh=im.get_width(),im.get_height();raw=im.get_pixels();stride=im.get_rowstride()
  actual=b''.join(raw[i*stride:i*stride+ww*3] for i in range(hh))
  m=Mixed();m.cp.add(0x2022);m.namespace[526]=955
  v=expect(m,state(s,c,a));l=line_oracle(v,ww-26,s.encode());_,_,lines,cl,cx,*_=struct.unpack_from('<8I',l)
  if scroll is None:scroll=max(0,min(cl-hh//48+1,lines-hh//48))
  desc=(ww,hh,12,40,0x18362d,0xf2f8f4,0xbcdde5,0x116c60,0x18362d,256,48,0)
  want,_=pixel_oracle((ROOT/'r30v/299.bin').read_bytes(),v,l,desc,scroll,cl,cx)
  want=b''.join(bytes((r,g,b)) for b,g,r,_ in struct.iter_unpack('<BBBB',want))
  assert actual==want,(s[:20],c,a,ww,hh,sum(x!=y for x,y in zip(actual,want)))
 try:
  w=desktop.wait(lambda:alive() and desktop.window_id(d));pump();x.XSetInputFocus(d.d,w,1,0);d.sync(d.d,0);pump()
  exact('');key('a');exact('a');copy('a',True);ok('real English key and native X11 clipboard ownership')
  paste('aক্ষিb');exact('aক্ষিb');copy('aক্ষিb',True);ok('independent GTK peer mixed Bengali/English paste and copy')
  key(Gdk.KEY_End);key(Gdk.KEY_Left);key(Gdk.KEY_Left,shift=True);copy('ক্ষি',cut=True);copy('ab',True);ok('Bengali cluster selection, cut and copy')
  paste('aকিb');key(Gdk.KEY_End);key(Gdk.KEY_Left);key(Gdk.KEY_BackSpace);copy('ab',True);ok('Bengali whole-cluster BackSpace')
  paste('aক্ষিb');key(Gdk.KEY_Home);key(Gdk.KEY_Right);key(Gdk.KEY_Delete);copy('ab',True);ok('Bengali whole-cluster Delete')
  key('a',True);paste('Project Zero   •   বাংলা লেখা');copy('Project Zero   •   বাংলা লেখা',True);ok('historical bullet and Bengali regression')
  # Withhold peer dispatch until after a caret movement.
  key(Gdk.KEY_End);cb.set_text('stale',-1);disp.sync();key('v',True,pump_after=False)
  key(Gdk.KEY_Home,pump_after=False);time.sleep(.12);pump(.3)
  copy('Project Zero   •   বাংলা লেখা',True);ok('actual stale clipboard reply discarded after caret movement')
  paste('😀');copy('Project Zero   •   বাংলা লেখা',True);ok('unsupported text refusal preserves committed content')
  paste('a'*1024);copy('a'*1024,True);paste('b'*1025);copy('a'*1024,True);ok('full-capacity clipboard, oversize refusal')
  key('a',True);paste('English বাংলা - text বাংলা\nSecond sentence\nThird line\nFourth line\nFifth line\nSixth line');key(Gdk.KEY_Home)
  before=frame().get_pixels();key(Gdk.KEY_End);after=frame().get_pixels();assert before!=after;ok('native document-end reveal')
  key(Gdk.KEY_Home);before=frame().get_pixels();assert d.motion(d.d,0,20,20,0);assert d.button(d.d,5,1,0) and d.button(d.d,5,0,0);d.sync(d.d,0);pump();assert frame().get_pixels()!=before;ok('actual wheel scrolling')
  assert x.XResizeWindow(d.d,w,320,144);d.sync(d.d,0);pump();im=frame();assert (im.get_width(),im.get_height())==(320,144);ok('actual resize and native reflow')
  key('a',True);phrase='A-B C বাংলা A/B C বাংলা A-B C বাংলা';paste(phrase);key(Gdk.KEY_Home);exact(phrase,0,0,0);ok('exact Unicode-opportunity wrapped viewport on Xorg')
  if preview:im.savev(str(preview),'png',[],[])
  key('a',True);paste('abc');key(Gdk.KEY_Home);frame()
  assert d.motion(d.d,0,12,20,0) and d.button(d.d,1,1,0)
  assert d.motion(d.d,0,72,20,0) and d.button(d.d,1,0,0);d.sync(d.d,0);pump()
  copy('abc');ok('actual native pointer drag selection')
  key('a',True);paste('aক্ষিb');key(Gdk.KEY_Home);key(Gdk.KEY_End,shift=True);exact('aক্ষিb',len('aক্ষিb'.encode()),0);copy('aক্ষিb');ok('native keyboard selection and exact pixels')
  sp.run(['setxkbmap','-layout','us,in','-variant',',ben'],check=True,timeout=5)
  x.XkbLockGroup.argtypes=[C.c_void_p,C.c_uint,C.c_uint];x.XkbLockGroup.restype=C.c_int
  def group(i):
   assert x.XkbLockGroup(d.d,0x100,i);d.sync(d.d,0);pump()
  group(0);key('a',True);key('a');key(' ');group(1)
  try:
   for ch in 'bexne kd':key(ch)
   key(',',shift=True);key('f');copy('a বাংলা ক্ষি',True)
  finally:group(0)
  ok('actual US and Bangla XKB keys and clipboard shortcuts')
  key('q',True,pump_after=False);out,err=p.communicate(timeout=5);assert p.returncode==0 and not out and not err,(p.returncode,out,err);ok('clean exit')
  print('PASS',len(steps),'actual GTK-free Xorg desktop groups')
 finally:
  if p.poll() is None:p.kill();p.wait()
  d.close(d.d)
if __name__=='__main__':
 desktop.exercise=exercise;desktop.main(*sys.argv[1:])
