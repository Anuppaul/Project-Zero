"""External actual Xorg presentation test for the native composition pane.

Reference projection is independently shaped by HarfBuzz. The tested raster
component is called separately to establish expected raw native pixels; the
renderer has its own independent verification suite.
"""
from pathlib import Path
import ctypes as C,sys,time,struct,subprocess as sp
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30t'))
from test_display import state,expect
from test_text import setup,native,Mixed
sys.path.insert(0,str(ROOT/'r30q'))
import test_desktop as desktop
from native_pane import W,H,PIX
BG=0xf2f8f4

def exercise(exe,preview):
    import gi
    gi.require_version('Gtk','3.0')
    gi.require_version('Gdk','3.0')
    gi.require_version('GdkX11','3.0')
    from gi.repository import Gtk,Gdk,GLib
    entries,_,_,_,raster=setup(ROOT/'r30s/expanded.pzc')
    renderer=native((ROOT/'r30u/294.bin').read_bytes())
    atlas=C.create_string_buffer(entries[291])
    fmt='<12I4Q'
    desc=struct.pack(fmt,W,H,12,46,0x18362d,BG,0xbcdde5,0x116c60,0x18362d,256,48,0,
                     C.cast(raster,C.c_void_p).value,C.addressof(atlas),len(entries[291]),0)
    oracle=Mixed()
    d=desktop.Display();x=d.x
    x.XSetInputFocus.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_ulong]
    x.XGetInputFocus.argtypes=[C.c_void_p,C.POINTER(C.c_ulong),C.POINTER(C.c_int)]
    x.XMoveWindow.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int]
    x.XInternAtom.argtypes=[C.c_void_p,C.c_char_p,C.c_int];x.XInternAtom.restype=C.c_ulong
    x.XGetSelectionOwner.argtypes=[C.c_void_p,C.c_ulong];x.XGetSelectionOwner.restype=C.c_ulong
    atom=x.XInternAtom(d.d,b'CLIPBOARD',0)
    clipboard=Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    ctx=GLib.MainContext.default();display=Gdk.Display.get_default()
    p=sp.Popen([exe],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
    steps=[]
    def alive():
        assert p.poll() is None,('unexpected process exit',p.returncode,p.communicate() if p.poll() is not None else '')
        return True
    def pump(seconds=.12):
        t=time.monotonic()+seconds
        while time.monotonic()<t:
            alive()
            while ctx.pending():ctx.iteration(False)
            time.sleep(.002)
    def key(s,ctrl=False,shift=False,hold=False):
        actual,revert=C.c_ulong(),C.c_int()
        x.XGetInputFocus(d.d,C.byref(actual),C.byref(revert));assert actual.value==w
        keys=([Gdk.KEY_Control_L] if ctrl else [])+([Gdk.KEY_Shift_L] if shift else [])
        keys.append(ord(s) if isinstance(s,str) else s)
        for down,seq in ((1,keys),(0,reversed(keys))):
            for sym in seq:
                code=d.keycode(d.d,sym);assert code and d.key(d.d,code,down,0)
        d.sync(d.d,0)
    def paste(s):
        clipboard.set_text(s,-1);display.sync();pump(.08);key('v',ctrl=True);pump(.35)
    def copy(s):
        clipboard.set_text('unrelated clipboard owner',-1);display.sync()
        owner=x.XGetSelectionOwner(d.d,atom);key('c',ctrl=True);pump()
        assert x.XGetSelectionOwner(d.d,atom) not in (0,owner)
        answer=[];clipboard.request_text(lambda cb,text,data:answer.append(text),None)
        t=time.monotonic()+3
        while not answer and time.monotonic()<t:pump(.01)
        assert answer==[s],(answer,s)
    def capture():
        x.XMoveWindow(d.d,w,0,0);d.sync(d.d,0);pump(.08)
        x0,y0,ww,hh=d.geom(w);assert (x0,y0)==(0,0)
        image=Gdk.pixbuf_get_from_window(Gdk.get_default_root_window(),0,0,ww,hh);assert image
        assert image.get_n_channels()==3
        raw=image.get_pixels();stride=image.get_rowstride()
        needle=bytes((0xf2,0xf8,0xf4))*W
        # Find a full first row of the distinctive native canvas. There may
        # be additional identical rows, so inspect the first candidate.
        for yy in range(hh-H+1):
            row=raw[yy*stride:yy*stride+ww*3]
            xx=row.find(needle)
            if xx>=0 and xx%3==0:
                return b''.join(raw[i*stride+xx:i*stride+xx+W*3] for i in range(yy,yy+H)),image
        raise AssertionError('native pane not found')
    def expected(st):
        view=expect(oracle,st);out=C.create_string_buffer(PIX*4)
        ret=renderer(view,len(view),desc,80,out,PIX)
        if ret<0:return bytes((0xf2,0xf8,0xf4))*PIX
        return b''.join(bytes((r,g,b)) for b,g,r,a in struct.iter_unpack('<BBBB',out.raw))
    def check(label,s,cur=None,anchor=None,pre='',pc=0):
        n=len(s.encode());cur=n if cur is None else cur;anchor=cur if anchor is None else anchor
        wanted=expected(state(s,cur,anchor,pre,pc))
        seen,img=capture()
        if seen!=wanted:
            img.savev('/tmp/r30u-window-failure.png','png',[],[])
            print('first sample',seen[:30].hex(),wanted[:30].hex(),flush=True)
        assert seen==wanted,(label,sum(a!=b for a,b in zip(seen,wanted)),len(seen),len(wanted))
        steps.append(label);print('PASS actual native pane pixels:',label,flush=True);return img
    try:
        w=desktop.wait(lambda: alive() and desktop.window_id(d))
        pump();x.XSetInputFocus(d.d,w,1,0);d.sync(d.d,0);pump()
        check('empty caret','')
        key('a');pump();check('English commit','a')
        def hex_start():
            for sym in [Gdk.KEY_Control_L,Gdk.KEY_Shift_L]:
                assert d.key(d.d,d.keycode(d.d,sym),1,0)
            for ch in 'u995':
                code=d.keycode(d.d,ord(ch));assert d.key(d.d,code,1,0) and d.key(d.d,code,0,0)
            d.sync(d.d,0);pump()
        def hex_end(sym):
            code=d.keycode(d.d,sym);assert d.key(d.d,code,1,0) and d.key(d.d,code,0,0)
            for modifier in [Gdk.KEY_Shift_L,Gdk.KEY_Control_L]:
                assert d.key(d.d,d.keycode(d.d,modifier),0,0)
            d.sync(d.d,0);pump()
        hex_start()
        check('actual GTK preedit underline','a',pre='u995',pc=4)
        hex_end(Gdk.KEY_Escape);check('actual GTK preedit cancellation','a')
        hex_start();hex_end(Gdk.KEY_Return);check('actual GTK Bengali commit','a'+chr(0x995))
        key(Gdk.KEY_BackSpace);pump();check('native pane after Bengali deletion','a')
        key('b');pump();check('English pair','ab')
        key(Gdk.KEY_Left,shift=True);pump();check('backward selection','ab',1,2)
        copy('b')
        paste('ক্ষি');check('Bengali replacement','aক্ষি')
        key(Gdk.KEY_Home);pump();check('caret at beginning','aক্ষি',0)
        key(Gdk.KEY_End);pump();check('caret at end','aক্ষি')
        key('a',ctrl=True);pump();check('all selected','aক্ষি',len('aক্ষি'.encode()),0)
        copy('aক্ষি')
        paste('Project Zero\nবাংলা');img=check('English Bengali multiline','Project Zero\nবাংলা')
        if preview:img.savev(str(preview),'png',[],[])
        key('a',ctrl=True);paste('a'*1024);check('overflow clears native pane but preserves editor','a'*1024)
        key('a',ctrl=True);copy('a'*1024);paste('বাংলা');check('recover native pane after overflow','বাংলা')
        key('q',ctrl=True);out,err=p.communicate(timeout=5);assert p.returncode==0 and not out and not err,(p.returncode,err)
        print('PASS',len(steps),'actual native pane pixel/transaction groups')
    finally:
        if p.poll() is None:p.kill();p.wait()
        d.close(d.d)

if __name__=='__main__':
    desktop.exercise=exercise;desktop.main(*sys.argv[1:])
