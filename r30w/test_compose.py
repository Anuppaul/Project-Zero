"""External authenticated Xorg local-XIM, compose commits and pointer test."""
import ctypes as C,os,sys,time,subprocess as sp
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30q'))
import test_desktop as desktop
desktop.TITLE=b'Project Zero Native X11'

def exercise(exe,_preview):
 import gi
 gi.require_version('Gtk','3.0');gi.require_version('Gdk','3.0')
 from gi.repository import Gtk,Gdk,GLib
 # Deliberately unambiguous local Compose mapping: no direct Bengali hardware
 # key exists in US XKB layout, proving the observed commit came from XIM.
 compose=Path(os.environ['HOME'])/'compose'
 compose.write_text('<Multi_key> <b> <n> : "বাংলা"\n',encoding='utf-8')
 os.environ.update(XMODIFIERS='@im=none',XCOMPOSEFILE=str(compose))
 sp.run(['setxkbmap','-layout','us','-option','compose:ralt'],check=True,timeout=5)
 d=desktop.Display();x=d.x
 x.XSetInputFocus.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_ulong]
 x.XMoveWindow.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int]
 cb=Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD);display=Gdk.Display.get_default();ctx=GLib.MainContext.default()
 p=sp.Popen([exe],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
 def alive():
  assert p.poll() is None,('native terminated',p.returncode,p.communicate());return True
 def pump(delay=.1):
  end=time.monotonic()+delay
  while time.monotonic()<end:
   alive()
   while ctx.pending():ctx.iteration(False)
   time.sleep(.002)
 def key(k,ctrl=False,pump_after=True):
  keys=([Gdk.KEY_Control_L] if ctrl else [])+[ord(k) if isinstance(k,str) else k]
  for down,seq in ((1,keys),(0,reversed(keys))):
   for s in seq:
    code=d.keycode(d.d,s);assert code and d.key(d.d,code,down,0)
  d.sync(d.d,0)
  if pump_after:pump()
 def copy(expected,all_text=True):
  if all_text:key('a',True)
  cb.set_text('independent owner',-1);display.sync();pump(.05)
  key('c',True)
  got=[];cb.request_text(lambda _cb,text,_data:got.append(text),None)
  end=time.monotonic()+3
  while not got and time.monotonic()<end:pump(.03)
  assert got==[expected],(got,expected)
 try:
  w=desktop.wait(lambda:alive() and desktop.window_id(d))
  assert x.XMoveWindow(d.d,w,0,0)
  x.XSetInputFocus(d.d,w,1,0);d.sync(d.d,0);pump(.2)
  key('a');key(Gdk.KEY_Multi_key);key('b');key('n')
  copy('aবাংলা')
  print('PASS actual local XIM Multi_key compose into Bengali UTF8',flush=True)
  key('a',True)
  cb.set_text('abc',-1);display.sync();pump(.05);key('v',True);pump()
  key(Gdk.KEY_Home)
  assert d.motion(d.d,0,12,20,0);assert d.button(d.d,1,1,0)
  assert d.motion(d.d,0,500,20,0);assert d.button(d.d,1,0,0)
  d.sync(d.d,0);pump()
  copy('abc',False)
  print('PASS actual native drag selection on Xorg',flush=True)
  key('q',True,False)
  out,err=p.communicate(timeout=5);assert p.returncode==0 and not out and not err,(p.returncode,out,err)
 finally:
  if p.poll() is None:p.kill()
  p.wait(timeout=5);d.close(d.d)

if __name__=='__main__':
 desktop.exercise=exercise;desktop.main(*sys.argv[1:])
