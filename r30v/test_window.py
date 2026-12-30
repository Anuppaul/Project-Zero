"""External actual Xorg presentation test for the single-surface native editor.

Reference projection is independently shaped by HarfBuzz. The independent raster oracle
computes expected raw pixels; the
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
from test_wrap import oracle as wrap
from test_viewport import oracle as viewport
BG=0xf2f8f4

def exercise(exe,preview):
    import gi
    gi.require_version('Gtk','3.0')
    gi.require_version('Gdk','3.0')
    gi.require_version('GdkX11','3.0')
    from gi.repository import Gtk,Gdk,GLib
    entries,*_=setup(ROOT/'r30s/expanded.pzc')
    oracle=Mixed()
    d=desktop.Display();x=d.x
    x.XSetInputFocus.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_ulong]
    x.XGetInputFocus.argtypes=[C.c_void_p,C.POINTER(C.c_ulong),C.POINTER(C.c_int)]
    x.XMoveWindow.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int]
    x.XResizeWindow.argtypes=[C.c_void_p,C.c_ulong,C.c_uint,C.c_uint]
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
        image=Gdk.pixbuf_get_from_window(Gdk.get_default_root_window(),0,0,ww,hh);assert image and image.get_n_channels()==3
        raw=image.get_pixels();stride=image.get_rowstride()
        return b''.join(raw[i*stride:i*stride+ww*3] for i in range(hh)),image,ww,hh
    def expected(st,ww,hh,scroll=None,aff=None):
        view=expect(oracle,st);layout=wrap(view,ww-26)
        assert layout
        _,_,nl,cl,cx,*_=struct.unpack_from('<8I',layout)
        if aff is not None:cl,cx=aff
        vis=hh//48
        if scroll is None:scroll=max(0,min(cl-vis+1,nl-vis))
        desc=(ww,hh,12,40,0x18362d,BG,0xbcdde5,0x116c60,0x18362d,256,48,0)
        result=viewport((ROOT/'r30v/299.bin').read_bytes(),view,layout,desc,scroll,cl,cx)
        assert result is not None
        pixels,_=result
        return b''.join(bytes((r,g,b)) for b,g,r,a in struct.iter_unpack('<BBBB',pixels)),scroll,layout
    def check(label,s,cur=None,anchor=None,pre='',pc=0,scroll=None,aff=None):
        n=len(s.encode());cur=n if cur is None else cur;anchor=cur if anchor is None else anchor
        seen,img,ww,hh=capture()
        wanted,offset,layout=expected(state(s,cur,anchor,pre,pc),ww,hh,scroll,aff)
        if seen!=wanted:
            img.savev('/tmp/r30v-window-failure.png','png',[],[])
        assert seen==wanted,(label,sum(a!=b for a,b in zip(seen,wanted)),ww,hh,offset)
        steps.append(label);print('PASS actual native editor:',label,flush=True)
        return img,offset,layout
    def click(xx,yy,button=1):
        assert d.motion(d.d,0,xx,yy,0) and d.button(d.d,button,1,0) and d.button(d.d,button,0,0)
        d.sync(d.d,0);pump()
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
        key(Gdk.KEY_BackSpace);pump();check('native editor after Bengali deletion','a')
        key('b');pump();check('English pair','ab')
        key(Gdk.KEY_Left,shift=True);pump();check('backward selection','ab',1,2)
        copy('b')
        paste('ক্ষি');check('Bengali replacement','aক্ষি')
        key(Gdk.KEY_Home);pump();check('caret at beginning','aক্ষি',0)
        key(Gdk.KEY_End);pump();check('caret at end','aক্ষি')
        key('a',ctrl=True);pump();check('all selected','aক্ষি',len('aক্ষি'.encode()),0)
        copy('aক্ষি')
        paste('Project Zero\nবাংলা');img,_,_=check('English Bengali multiline','Project Zero\nবাংলা')
        key('a',ctrl=True);paste('aaa\naaa\naaa');key(Gdk.KEY_Home);key(Gdk.KEY_Right);key(Gdk.KEY_Down);pump()
        check('vertical desired column','aaa\naaa\naaa',5,scroll=0)
        key(Gdk.KEY_Down);pump();check('second desired column','aaa\naaa\naaa',9,scroll=0)
        key('a',ctrl=True);paste('abc');key(Gdk.KEY_Home);pump()
        _,_,lay=check('before pointer hit','abc',0)
        nl=struct.unpack_from('<I',lay,8)[0];g=struct.unpack_from('<8I',lay,32+32*nl)
        click(12+g[6],30);check('pointer caret hit','abc',1)
        key('x');pump();_,_,lay=check('pointer insertion','axbc',2)
        nl=struct.unpack_from('<I',lay,8)[0]
        g2=struct.unpack_from('<8I',lay,32+32*nl+32)
        assert d.motion(d.d,0,12,30,0) and d.button(d.d,1,1,0)
        d.sync(d.d,0);pump()
        assert d.motion(d.d,0,12+g2[6],30,0) and d.button(d.d,1,0,0)
        d.sync(d.d,0);pump();check('native pointer drag selection','axbc',2,0);copy('ax')
        paste('😀');check('unsupported paste preserves selection','axbc',2,0)
        key('a',ctrl=True);s='English বাংলা word wrap '*12;paste(s)
        _,sc,_=check('automatic wrap and caret reveal',s)
        assert sc>0
        click(40,40,4);check('wheel scroll up',s,scroll=sc-1)
        click(40,40,5);check('wheel scroll down',s,scroll=sc)
        key(Gdk.KEY_Home);pump();_,_,lay=check('Home reveals beginning',s,0,scroll=0)
        row=struct.unpack_from('<8I',lay,32);assert row[7]==1
        click(12+row[6],30);check('upstream soft-wrap caret',s,row[5],scroll=0,aff=(0,row[6]))
        key(Gdk.KEY_Right);pump();check('downstream soft-wrap caret',s,row[5],scroll=0,aff=(1,0))
        key(Gdk.KEY_Home);pump()
        x.XResizeWindow(d.d,w,320,144);d.sync(d.d,0);pump(.3)
        check('resize reflow',s,0,scroll=0)
        key(Gdk.KEY_End);pump();img,sc,_=check('End reveals final wrapped line',s)
        if preview:img.savev(str(preview),'png',[],[])
        key('a',ctrl=True);pump();copy(s)
        full='ক'*341+'a';paste(full);key('a',ctrl=True);pump();copy(full)
        key(Gdk.KEY_Home);pump();check('full capacity wrapped at beginning',full,0,scroll=0)
        key(Gdk.KEY_End);pump();check('full capacity wrapped at end',full)
        key('a',ctrl=True);paste(full+'b');key('a',ctrl=True);pump();copy(full)
        key('q',ctrl=True);out,err=p.communicate(timeout=5);assert p.returncode==0 and not out and not err,(p.returncode,err)
        print('PASS',len(steps),'actual native editor pixel/transaction groups')
    finally:
        if p.poll() is None:p.kill();p.wait()
        d.close(d.d)

if __name__=='__main__':
    desktop.exercise=exercise;desktop.main(*sys.argv[1:])
