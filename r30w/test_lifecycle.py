"""Independent real private Xorg redraw/close/disconnect checks (GTK-free target)."""
from pathlib import Path
import ctypes as C, sys, time, subprocess as sp, os
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30q'))
import test_desktop as desktop
desktop.TITLE=b'Project Zero Native X11'

class ClientData(C.Union):
    _fields_=[('b',C.c_char*20),('s',C.c_short*10),('l',C.c_long*5)]
class ClientMessage(C.Structure):
    _fields_=[('type',C.c_int),('serial',C.c_ulong),('send_event',C.c_int),('display',C.c_void_p),
              ('window',C.c_ulong),('message_type',C.c_ulong),('format',C.c_int),('data',ClientData)]
class Event(C.Union):
    _fields_=[('client',ClientMessage),('pad',C.c_long*24)]

def exercise(exe,_):
    import gi
    gi.require_version('Gdk','3.0')
    from gi.repository import Gdk,GLib
    d=desktop.Display();x=d.x
    os.environ['XMODIFIERS']='@im=none'
    for sym,args,rest in [
        ('XSetInputFocus',[C.c_void_p,C.c_ulong,C.c_int,C.c_ulong],C.c_int),
        ('XGetInputFocus',[C.c_void_p,C.POINTER(C.c_ulong),C.POINTER(C.c_int)],C.c_int),
        ('XMoveWindow',[C.c_void_p,C.c_ulong,C.c_int,C.c_int],C.c_int),
        ('XMapWindow',[C.c_void_p,C.c_ulong],C.c_int),
        ('XUnmapWindow',[C.c_void_p,C.c_ulong],C.c_int),
        ('XClearArea',[C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_int],C.c_int),
        ('XDestroyWindow',[C.c_void_p,C.c_ulong],C.c_int),
        ('XKillClient',[C.c_void_p,C.c_ulong],C.c_int),
        ('XInternAtom',[C.c_void_p,C.c_char_p,C.c_int],C.c_ulong),
        ('XSendEvent',[C.c_void_p,C.c_ulong,C.c_int,C.c_long,C.POINTER(Event)],C.c_int),
    ]:
        f=getattr(x,sym);f.argtypes=args;f.restype=rest
    ctx=GLib.MainContext.default()
    def launch():
        p=sp.Popen([exe],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
        def alive():assert p.poll() is None,p.communicate();return True
        w=desktop.wait(lambda:alive() and desktop.window_id(d))
        x.XMoveWindow(d.d,w,0,0);x.XSetInputFocus(d.d,w,1,0);d.sync(d.d,0)
        return p,w,alive
    def pump(alive,sec=.18):
        deadline=time.monotonic()+sec
        while time.monotonic()<deadline:
            alive()
            while ctx.pending():ctx.iteration(False)
            time.sleep(.003)
    def capture(w,alive):
        pump(alive)
        gx,gy,width,height=d.geom(w);assert (gx,gy)==(0,0)
        image=Gdk.pixbuf_get_from_window(Gdk.get_default_root_window(),0,0,width,height)
        assert image and image.get_n_channels()==3
        raw=image.get_pixels();stride=image.get_rowstride()
        return b''.join(raw[i*stride:i*stride+width*3] for i in range(height))
    def key(w,alive,c):
        actual,revert=C.c_ulong(),C.c_int()
        x.XGetInputFocus(d.d,C.byref(actual),C.byref(revert));assert actual.value==w
        code=d.keycode(d.d,ord(c));assert code and d.key(d.d,code,1,0) and d.key(d.d,code,0,0)
        d.sync(d.d,0);pump(alive)
    try:
        p,w,alive=launch()
        try:
            before=capture(w,alive)
            # At first map the empty editor has a nonbackground caret.
            assert len(set(before))>3, 'startup mapped empty frame lacks caret'
            key(w,alive,'a');ink=capture(w,alive);assert ink!=before
            x.XClearArea(d.d,w,0,0,0,0,1);d.sync(d.d,0)
            assert capture(w,alive)==ink
            print('PASS actual X11 Exposure redraw reproduces all canvas pixels',flush=True)
            x.XUnmapWindow(d.d,w);d.sync(d.d,0);pump(alive)
            x.XMapWindow(d.d,w);d.sync(d.d,0)
            assert capture(w,alive)==ink
            print('PASS unmap/map reproduces complete native canvas',flush=True)
            ev=Event();ev.client.type=33;ev.client.send_event=1;ev.client.display=d.d
            ev.client.window=w;ev.client.message_type=x.XInternAtom(d.d,b'WM_PROTOCOLS',0)
            ev.client.format=32;ev.client.data.l[0]=x.XInternAtom(d.d,b'WM_DELETE_WINDOW',0)
            assert x.XSendEvent(d.d,w,0,0,C.byref(ev));d.sync(d.d,0)
            out,err=p.communicate(timeout=5);assert p.returncode==0 and not out and not err,(p.returncode,out,err)
            desktop.wait(lambda:not desktop.window_id(d))
            print('PASS standard WM_DELETE_WINDOW clean close',flush=True)
        finally:
            if p.poll() is None:p.kill();p.wait()
        p,w,alive=launch()
        try:
            pump(alive)
            x.XDestroyWindow(d.d,w);d.sync(d.d,0)
            out,err=p.communicate(timeout=5);assert p.returncode==0 and not out and not err,(p.returncode,out,err)
            desktop.wait(lambda:not desktop.window_id(d))
            print('PASS externally destroyed window clean close',flush=True)
        finally:
            if p.poll() is None:p.kill();p.wait()
        p,w,alive=launch()
        try:
            pump(alive)
            x.XKillClient(d.d,w);d.sync(d.d,0)
            out,err=p.communicate(timeout=5);assert p.returncode!=0 and not out,(p.returncode,out,err)
            assert b'XIO' in err or b'connection' in err.lower(),err
            desktop.wait(lambda:not desktop.window_id(d))
            print('PASS forced X11 client disconnect bounded nonzero exit',p.returncode,flush=True)
        finally:
            if p.poll() is None:p.kill();p.wait()
    finally:d.close(d.d)
if __name__=='__main__':
    desktop.exercise=exercise;desktop.main(*sys.argv[1:])
