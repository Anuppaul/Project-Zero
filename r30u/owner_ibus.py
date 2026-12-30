#!/usr/bin/env python3
"""External IBus GTK acceptance on a private rootful Xwayland display.
No daemon/engine installation, configuration change, owner-server XTEST, or
clipboard access. The operator selects the two engines via their own settings.
"""
import argparse
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess as sp
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'r30t'), str(ROOT/'r30q')]
from owner_xwayland import (Blocked, compositor, import_baseline, peer,
                            require, stop_process, wait_for, xserver_connection)
import test_desktop as desktop


def preflight(exe):
    checks, issues = {}, []
    for binary in ('Xwayland', 'ibus-daemon', 'setxkbmap'):
        checks[binary] = bool(shutil.which(binary))
        if not checks[binary]: issues.append(binary + ' unavailable')
    checks['native_editor'] = exe.is_file() and os.access(exe, os.X_OK) and hashlib.sha256(exe.read_bytes()).hexdigest() == '5ea74cd54b3512eabef82772e512b6a9ab3bef391081a3d7eb262a5818935a6d'
    if not checks['native_editor']: issues.append('pinned R30-R GTK editor unavailable or changed')
    checks['named_wayland'] = bool(os.environ.get('WAYLAND_DISPLAY')) and 'WAYLAND_SOCKET' not in os.environ
    if not checks['named_wayland']: issues.append('authorized named Wayland session unavailable')
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM): pass
        checks['unix_socket'] = True
    except OSError as exc:
        checks['unix_socket'] = False
        issues.append('Unix stream socket creation unavailable (errno=%d)' % exc.errno)
    try:
        import gi
        gi.require_version('IBus', '1.0')
        gi.require_version('Gtk','3.0')
        gi.require_version('GdkX11','3.0')
        checks['gi_ibus_gtk'] = True
    except (ImportError, ValueError):
        checks['gi_ibus_gtk'] = False
        issues.append('IBus and GTK3 introspection required (/usr/bin/python3)')
    return checks, issues


def bus_connect():
    # Keep the original owner IBus address before changing DISPLAY. Never
    # publish it; the private server has separate X authentication.
    from gi.repository import IBus
    IBus.init()
    address = IBus.get_address()
    if not address: raise Blocked('No existing IBus address')
    bus = IBus.Bus.new()
    if not bus.is_connected(): raise Blocked('IBus daemon is not connected')
    connection = bus.get_connection()
    if not connection: raise Blocked('IBus D-Bus connection unavailable')
    stream = connection.get_stream()
    credentials = stream.get_socket().get_credentials()
    require(credentials.get_unix_user() == os.getuid(), 'IBus peer UID mismatch')
    pid = credentials.get_unix_pid()
    require(pid > 0 and Path(f'/proc/{pid}/exe').resolve().name == 'ibus-daemon',
            'IBus peer is not an owned ibus-daemon')
    return bus, address, pid


def active(bus, name):
    require(bus.is_connected(), 'IBus service disconnected')
    engine = bus.get_global_engine()
    require(engine is not None and engine.get_name() == name,
            'Selected global IBus engine differs from requested profile')


def exercise(exe, bus, server, args, steps):
    import gi
    gi.require_version('Gtk', '3.0')
    gi.require_version('Gdk', '3.0')
    gi.require_version('GdkX11', '3.0')
    from gi.repository import Gtk, Gdk, GdkX11, GLib
    display = Gdk.Display.get_default()
    require(display is not None and isinstance(display, GdkX11.X11Display), 'private X11 GTK unavailable')
    context = GLib.MainContext.default()
    clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    d = desktop.Display()
    x = d.x
    x.XConnectionNumber.argtypes = [C.c_void_p]
    x.XConnectionNumber.restype = C.c_int
    with socket.socket(fileno=os.dup(x.XConnectionNumber(d.d))) as s:
        require(peer(s)[:2] == (server.pid, os.getuid()), 'External XTEST not connected to private server')
    for name, types, result in (
        ('XSetInputFocus', [C.c_void_p,C.c_ulong,C.c_int,C.c_ulong], C.c_int),
        ('XGetInputFocus', [C.c_void_p,C.POINTER(C.c_ulong),C.POINTER(C.c_int)], C.c_int),
        ('XRaiseWindow', [C.c_void_p,C.c_ulong], C.c_int),
        ('XInternAtom', [C.c_void_p,C.c_char_p,C.c_int], C.c_ulong),
        ('XGetSelectionOwner', [C.c_void_p,C.c_ulong], C.c_ulong)):
        fn=getattr(x,name); fn.argtypes=types; fn.restype=result
    atom = x.XInternAtom(d.d,b'CLIPBOARD',0)
    proc = None
    oracle = None
    current = None

    def alive():
        require(proc is not None and proc.poll() is None and server.poll() is None,
                'Native editor or private server terminated')
    def pump(seconds=.15):
        end=time.monotonic()+seconds
        while True:
            alive()
            while context.pending(): context.iteration(False)
            if time.monotonic()>=end: return
            time.sleep(.003)
    def focus(w):
        nonlocal current
        x.XRaiseWindow(d.d,w)
        x.XSetInputFocus(d.d,w,1,0)
        d.sync(d.d,0)
        current = w
        pump(.25)
    def key(symbol, ctrl=False):
        alive()
        actual, revert = C.c_ulong(), C.c_int()
        x.XGetInputFocus(d.d,C.byref(actual),C.byref(revert))
        require(actual.value == current, 'Test window lost focus')
        keys=([Gdk.KEY_Control_L] if ctrl else [])+[ord(symbol) if isinstance(symbol,str) else symbol]
        for down, seq in [(1,keys),(0,reversed(keys))]:
            for sym in seq:
                code=d.keycode(d.d,sym)
                require(code and d.key(d.d,code,down,0),'XTEST key unavailable')
        d.sync(d.d,0)
        pump(.07)
    def chars(string):
        for char in string: key(char)
    def copy(expected):
        key('a',ctrl=True)
        clipboard.set_text('Project Zero independent test clipboard nonce',-1)
        display.sync()
        owner=x.XGetSelectionOwner(d.d,atom)
        require(owner!=0,'Independent test clipboard ownership failed')
        key('c',ctrl=True)
        wait_for(lambda:x.XGetSelectionOwner(d.d,atom) not in (0,owner))
        answer=[]
        clipboard.request_text(lambda cb,text,data:answer.append(text),None)
        end=time.monotonic()+5
        while not answer and time.monotonic()<end: pump(.01)
        require(answer == [expected], 'Native exact clipboard mismatch')
        key(Gdk.KEY_End)
    def pixels(w):
        _,_,width,height=d.geom(w)
        foreign=GdkX11.X11Window.foreign_new_for_display(display,w)
        image=Gdk.pixbuf_get_from_window(foreign,0,0,width,height)
        require(image is not None, 'Native window capture failed')
        return bytes(image.get_pixels())
    def module_loaded(pid):
        return any('r-x' in line and line.endswith('/im-ibus.so')
                   for line in Path(f'/proc/{pid}/maps').read_text().splitlines())
    def select_engine(label,name):
        print('Select the requested %s IBus engine in your desktop controls, then press Enter here.'%label,
              file=sys.stderr,flush=True)
        input()
        active(bus,name)
    try:
        proc=sp.Popen([str(exe)],stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        native=wait_for(lambda: desktop.window_id(d) if proc.poll() is None else None)
        oracle=Gtk.Window(title='Project Zero independent IBus probe')
        oracle.set_default_size(350,160)
        oracle.add(Gtk.Label(label='Independent IBus signal probe (test only)'))
        im=Gtk.IMMulticontext.new()
        commits=[]; preedits=[]
        im.connect('commit',lambda obj,txt: commits.append(txt))
        im.connect('preedit-changed',lambda obj:preedits.append(obj.get_preedit_string()[0]))
        def filter_event(widget,event):
            im.filter_keypress(event)
            return True
        oracle.connect('key-press-event',filter_event)
        oracle.connect('key-release-event',filter_event)
        oracle.connect('focus-in-event',lambda *_:(im.focus_in(),False)[1])
        oracle.connect('focus-out-event',lambda *_:(im.reset(),im.focus_out(),False)[2])
        oracle.realize()
        im.set_client_window(oracle.get_window())
        im.set_use_preedit(True)
        oracle.show_all(); pump(.15)
        probe=GdkX11.X11Window.get_xid(oracle.get_window())
        select_engine('English',args.english_engine)
        focus(probe); commits.clear(); preedits.clear()
        chars('zero'); pump(.4)
        require(''.join(commits)=='zero','Independent English IM commit mismatch')
        require(module_loaded(os.getpid()),'Independent GTK im-ibus module not loaded')
        steps.append('External IBus GTK independent English commit signals')
        focus(native); chars('zero'); pump(.4)
        require(module_loaded(proc.pid),'Native executable GTK im-ibus module not loaded')
        active(bus,args.english_engine); copy('zero')
        steps.append('Native GTK im-ibus mapping and exact English keyboard/clipboard')
        select_engine('Bengali',args.bengali_engine)
        focus(probe); im.reset(); commits.clear(); preedits.clear()
        chars(args.preedit_keys); pump(.4)
        require(not commits and preedits and preedits[-1] and
                any('\u0980'<=ch<='\u09ff' for ch in preedits[-1]),
                'Independent Bengali preedit not observed before commit')
        key(Gdk.KEY_Escape); pump(.3)
        require(not commits and preedits[-1]=='','Independent Bengali cancellation failed')
        steps.append('External GTK Bengali nonempty preedit and Escape cancellation signals')
        commits.clear(); preedits.clear()
        chars(args.preedit_keys); pump(.3)
        require(not commits and preedits and preedits[-1], 'Independent Bengali second preedit missing')
        key(Gdk.KEY_Return if args.commit_key=='Return' else Gdk.KEY_space); pump(.4)
        require(''.join(commits)=='বাংলা' and preedits[-1]=='', 'Independent Bengali exact commit or clearing mismatch')
        steps.append('External GTK Bengali exact commit and cleared preedit signals')
        focus(native); before=pixels(native)
        chars(args.preedit_keys); pump(.3)
        require(pixels(native)!=before,'Native Bengali preedit did not change rendered window')
        key(Gdk.KEY_Escape); pump(.3); copy('zero')
        steps.append('Native Bengali preedit render and cancellation preserves exact English bytes')
        chars(args.preedit_keys); pump(.3)
        key(Gdk.KEY_Return if args.commit_key=='Return' else Gdk.KEY_space); pump(.4)
        active(bus,args.bengali_engine); copy('zeroবাংলা')
        steps.append('Native mixed English/Bengali input from actual IBus, exact clipboard bytes')
        key('q',ctrl=True)
        require(proc.wait(timeout=5)==0,'Native editor unclean shutdown')
        steps.append('Native process clean shutdown')
    finally:
        if oracle is not None: oracle.destroy()
        stop_process(proc)
        d.close(d.d)


def run(exe,args,checks,steps):
    compositor()
    bus,address,pid=bus_connect()
    checks['owned_ibus_daemon']=True
    checks['same_user_wayland_peer']=True
    base=import_baseline()
    server=None
    with tempfile.TemporaryDirectory(prefix='pz-ibus-') as td:
        auth=Path(td)/'authority'
        number=next((n for n in range(200,260) if not Path(f'/tmp/.X{n}-lock').exists()
                     and not Path(f'/tmp/.X11-unix/X{n}').exists()),None)
        if number is None: raise Blocked('No candidate private X display')
        auth.write_bytes(base.auth_record(os.urandom(16),number)); auth.chmod(0o600)
        executable=shutil.which('Xwayland')
        try:
            server=sp.Popen([executable,f':{number}','-geometry','1024x768','-noreset','-nolisten','tcp','-auth',str(auth)],
                            stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            def ready():
                require(server.poll() is None,'Private Xwayland failed')
                try:
                    with xserver_connection(number,server.pid): return True
                except OSError: return False
            wait_for(ready,15)
            require(Path(f'/proc/{server.pid}/exe').resolve()==Path(executable).resolve(),'Private Xwayland executable mismatch')
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
                try:
                    s.connect('\0'+f'/tmp/.X11-unix/X{number}')
                    require(peer(s)[:2]==(server.pid,os.getuid()),'Private abstract X endpoint mismatch')
                except OSError as e:
                    if e.errno not in (2,111): raise
            checks['private_xwayland_identity']=True
            os.environ.update(DISPLAY=f':{number}',XAUTHORITY=str(auth),GDK_BACKEND='x11',
                              GTK_IM_MODULE='ibus',IBUS_ADDRESS=address,NO_AT_BRIDGE='1')
            sp.run(['setxkbmap','-layout','us','-option',''],check=True,timeout=5,
                   stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            exercise(exe,bus,server,args,steps)
            require(Path(f'/proc/{pid}/exe').resolve().name=='ibus-daemon' and bus.is_connected(), 'IBus daemon disappeared')
        finally:
            stop_process(server)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('executable',type=Path)
    ap.add_argument('--run',action='store_true',help='authorize private Xwayland test and interactive engine switches')
    ap.add_argument('--english-engine',default='xkb:us::eng')
    ap.add_argument('--bengali-engine')
    ap.add_argument('--preedit-keys',help='uncommitted ASCII sequence producing বাংলা in selected Bengali engine')
    ap.add_argument('--commit-key',choices=('Return','Space'),default='Return')
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    if not __debug__: ap.error('assertions required')
    exe=args.executable.resolve()
    if args.run and (not args.bengali_engine or not args.preedit_keys or
                     not args.preedit_keys.isascii() or not args.preedit_keys.isalnum() or
                     not args.preedit_keys.islower() or len(args.preedit_keys)>64 or not sys.stdin.isatty()):
        ap.error('authorized interactive run requires Bengali engine and lowercase ASCII preedit sequence (1-64 characters)')
    checks,issues=preflight(exe)
    steps=[]; status='BLOCKED'; code=2
    if not issues:
        if not args.run: status='READY_FOR_AUTHORIZED_RUN'; code=3
        else:
            try:
                run(exe,args,checks,steps)
                status='PASS_IBUS_PRIVATE_XWAYLAND_PROFILE'; code=0
            except Blocked as exc: issues.append(str(exc))
            except AssertionError as exc:
                status='FAIL'; code=1; issues.append(str(exc))
            except (OSError,ValueError,TypeError,AttributeError,RuntimeError,sp.SubprocessError,EOFError) as exc:
                status='FAIL'; code=1; issues.append(type(exc).__name__)
            except Exception as exc:
                # GLib errors can include private bus addresses. Only class name.
                status='FAIL'; code=1; issues.append(type(exc).__name__)
    report={'status':status,'profile':'Owned external IBus, GTK3 X11, private rootful Xwayland',
            'checks':checks,'completed_steps':steps,'issues':issues,
            'editor_sha256':hashlib.sha256(exe.read_bytes()).hexdigest() if checks['native_editor'] else None}
    receipt=json.dumps(report,indent=2)+'\n'
    if args.output: args.output.write_text(receipt)
    print(receipt,end=''); return code

if __name__=='__main__': raise SystemExit(main())
