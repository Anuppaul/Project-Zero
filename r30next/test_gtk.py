"""GTK 3 input signals as an external compatibility oracle on a private Xorg."""
from pathlib import Path
import os,sys,socket,tempfile,subprocess as sp,struct
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r26e'))
from gui_test import wait,auth_record

def session(folder):
    import gi
    gi.require_version('Gtk','3.0')
    gi.require_version('Gdk','3.0')
    from gi.repository import Gtk,Gdk
    window=Gtk.Window();window.show_all()
    im=Gtk.IMContextSimple.new()
    im.set_client_window(window.get_window());im.focus_in()
    events=[]
    def change(ctx):
        text,attrs,pos=ctx.get_preedit_string()
        events.append((0,text,len(text[:pos].encode()),0))
    im.connect('preedit-changed',change)
    im.connect('commit',lambda ctx,text:events.append((1,text,0,0)))
    def event(key,ctrl=False):
        e=Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        e.window=window.get_window();e.keyval=key
        e.state=Gdk.ModifierType(5 if ctrl else 0)
        e.hardware_keycode=Gdk.Keymap.get_for_display(window.get_display()).get_entries_for_keyval(key)[1][0].keycode
        e.set_device(window.get_display().get_default_seat().get_keyboard())
        im.filter_keypress(e.key)
    def input_hex(value,end=Gdk.KEY_Return):
        event(Gdk.KEY_U,True)
        for char in value:event(ord(char),True)
        event(end,True)
    event(ord('A'));input_hex('995');input_hex('9bf');input_hex('62',Gdk.KEY_Escape)
    im.focus_out();window.destroy()
    commits=''.join(t for op,t,_,_ in events if op==1)
    assert commits=='Aকি' and any(op==0 and t for op,t,_,_ in events),events
    def run(items):
        wire=b''.join(struct.pack('<4I',op,len(text.encode()),a,b)+text.encode() for op,text,a,b in items)
        out=sp.check_output([folder/'ime-edit'],input=wire,timeout=4)
        assert len(out)==2068
        size,cursor,anchor,pre,pc=struct.unpack_from('<5I',out)
        assert size==cursor==anchor and pre==pc==0
        return out[20:20+size].decode()
    assert run(events)==commits
    assert run(events+[(4,'',0,0)])=='A'
    print('C: GTK 3 IMContextSimple preedit, English and Bengali commits, Escape, whole-cluster delete passed',len(events),'signals')

with tempfile.TemporaryDirectory() as td:
    t=Path(td);cookie=os.urandom(16);display=next(i for i in range(180,235) if not Path(f'/tmp/.X{i}-lock').exists())
    auth=t/'auth';auth.write_bytes(auth_record(cookie,display));auth.chmod(0o600)
    os.environ.update(DISPLAY=f'127.0.0.1:{display}',XAUTHORITY=str(auth),GDK_BACKEND='x11',NO_AT_BRIDGE='1',LC_ALL='C.UTF-8')
    server=sp.Popen(['Xorg',f':{display}','-config',str(ROOT/'r26e/xorg.conf'),'-noreset','-nolisten','unix','-nolisten','local','-listen','tcp','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    try:
        def ready():
            assert server.poll() is None
            try:
                with socket.create_connection(('127.0.0.1',6000+display),timeout=.2):return True
            except OSError:return False
        wait(ready);session(Path(sys.argv[1]))
    finally:
        if server.poll() is None:server.terminate();server.wait(timeout=5)
