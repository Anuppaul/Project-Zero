"""Independent GTK-free X11 local XIM physical-key tests.

Run /usr/bin/python3 -B r30w/test_xim.py r30w/ime-x11. The existing
R30-Q launcher creates a disposable Xorg and a private, temporary HOME.
"""
import argparse
import ctypes as C
import os
from pathlib import Path
import subprocess as sp
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'r30q'))
import test_desktop as desktop
desktop.TITLE=b"Project Zero Native X11"


def exercise(exe, _):
    home = Path(os.environ['HOME'])
    assert str(home) == os.environ['XDG_RUNTIME_DIR']
    assert home == Path(os.environ['XAUTHORITY']).parent
    assert os.environ['DISPLAY'].startswith('127.0.0.1:')
    os.environ.update(XMODIFIERS='@im=none', GTK_IM_MODULE='xim',
                      XDG_CONFIG_HOME=str(home/'config'), XDG_CACHE_HOME=str(home/'cache'),
                      XDG_DATA_HOME=str(home/'data'), XDG_STATE_HOME=str(home/'state'))
    sp.run(['setxkbmap', '-layout', 'us', '-option', '', '-option', 'compose:ralt'],
           check=True, timeout=5)
    import gi
    gi.require_version('Gtk', '3.0')
    gi.require_version('Gdk', '3.0')
    gi.require_version('GdkX11', '3.0')
    from gi.repository import Gtk, Gdk, GLib, GdkX11

    display = Gdk.Display.get_default()
    clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    context = GLib.MainContext.default()
    d = desktop.Display()
    x = d.x
    x.XSetInputFocus.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_ulong]
    x.XGetInputFocus.argtypes = [C.c_void_p, C.POINTER(C.c_ulong), C.POINTER(C.c_int)]
    x.XInternAtom.argtypes = [C.c_void_p, C.c_char_p, C.c_int]
    x.XInternAtom.restype = C.c_ulong
    x.XGetSelectionOwner.argtypes = [C.c_void_p, C.c_ulong]
    x.XGetSelectionOwner.restype = C.c_ulong
    atom = x.XInternAtom(d.d, b'CLIPBOARD', 0)
    assert d.keycode(d.d, Gdk.KEY_Multi_key), 'Compose key unavailable'

    def launch(index, english, bengali):
        folder = home / str(index)
        folder.mkdir()
        config = folder / 'xlib'
        config.mkdir()
        compose = config / '.XCompose'
        # The default user table returns different text. Verify the specific
        # private Xlib XCOMPOSEFILE is the source of the observed strings.
        (folder / '.XCompose').write_text(
            '<Multi_key> <p> <z> : "fallback"\n'
            '<Multi_key> <b> <n> : "fallback"\n',
            encoding='utf-8')
        compose.write_text(
            f'<Multi_key> <p> <z> : "{english}"\n'
            f'<Multi_key> <b> <n> : "{bengali}"\n'
            '<Multi_key> <k> <s> : "ক্ষি"\n',
            encoding='utf-8')
        env = dict(os.environ, HOME=str(folder), XCOMPOSEFILE=str(compose))
        proc = sp.Popen([exe], env=env, cwd=folder, stdin=sp.DEVNULL,
                        stdout=sp.PIPE, stderr=sp.PIPE)

        def alive():
            if proc.poll() is not None:
                raise AssertionError(('Unexpected editor exit', proc.returncode, proc.communicate()))
            return True

        def pump(seconds):
            until = time.monotonic()+seconds
            while True:
                alive()
                while context.pending():
                    context.iteration(False)
                if time.monotonic() >= until:
                    return
                time.sleep(.001)

        def key(sym, ctrl=False, shift=False):
            actual, revert = C.c_ulong(), C.c_int()
            x.XGetInputFocus(d.d, C.byref(actual), C.byref(revert))
            assert actual.value == window, 'Test window lost focus'
            keys = ([Gdk.KEY_Control_L] if ctrl else []) + ([Gdk.KEY_Shift_L] if shift else [])
            keys.append(ord(sym) if isinstance(sym, str) else sym)
            for down, sequence in [(1, keys), (0, reversed(keys))]:
                for keysym in sequence:
                    code = d.keycode(d.d, keysym)
                    assert code and d.key(d.d, code, down, 0)
            d.sync(d.d, 0)

        def compose_keys(pair):
            key(Gdk.KEY_Multi_key)
            for char in pair:
                key(char)

        def copy(expected, select_all=True):
            if select_all:
                key('a', ctrl=True)
            clipboard.set_text('independent-clipboard-owner', -1)
            display.sync()
            owner = x.XGetSelectionOwner(d.d, atom)
            assert owner
            key('c', ctrl=True)
            desktop.wait(lambda: alive() and x.XGetSelectionOwner(d.d, atom) not in (0, owner))
            answer = []
            clipboard.request_text(lambda cb, text, data: answer.append(text), None)
            deadline = time.monotonic() + 3
            while not answer and time.monotonic() < deadline:
                pump(.005)
            assert answer == [expected], ('clipboard', answer, 'expected', expected)
            print('exact clipboard', repr(expected), flush=True)

        try:
            window = desktop.wait(lambda: alive() and desktop.window_id(d))
            pump(.09)
            target = GdkX11.X11Window.foreign_new_for_display(display, window)
            assert target
            desktop.wait(lambda: alive() and target.is_viewable())
            x.XSetInputFocus(d.d, window, 1, 0)
            d.sync(d.d, 0)
            pump(.10)
            mappings = Path(f'/proc/{proc.pid}/maps').read_text().splitlines()
            assert any('libX11.so' in line for line in mappings), 'libX11 mapping missing'
            assert not any(any(name in line for name in ('libgtk','libgdk','libpango','libcairo','im-xim.so')) for line in mappings), 'host transitively mapped toolkit/shaper library'
            print('Native process maps libX11, not Gtk/Gdk/Pango/Cairo',flush=True)
            key('a')
            compose_keys('pz')
            key(' ')
            compose_keys('bn')
            copy('a'+english+' '+bengali)
            compose_keys('ks')
            copy('ক্ষি')
            key(Gdk.KEY_End)
            key(Gdk.KEY_Left, shift=True)
            copy('ক্ষি', select_all=False)
            key('x')
            copy('x')
            clipboard.set_text('বাংলা input', -1)
            display.sync()
            key('v', ctrl=True)
            pump(.15)
            copy('বাংলা input')
            if index == 2:
                # Switch actual private keyboard to US and India Bangla, no
                # clipboard injection into the Bengali typing operation.
                sp.run(['setxkbmap','-layout','us,in','-variant',',ben'],check=True,timeout=5)
                x.XkbLockGroup.argtypes=[C.c_void_p,C.c_uint,C.c_uint]
                x.XkbLockGroup.restype=C.c_int
                def group(i):
                    assert x.XkbLockGroup(d.d,0x100,i)
                    d.sync(d.d,0);pump(.12)
                group(0);key('a',ctrl=True);key('a');key(' ')
                try:
                    group(1)
                    for ch in 'bexne kd':key(ch)
                    # physical shifted comma (Bengali ষ) then F (ি).
                    ctrl=d.keycode(d.d,Gdk.KEY_Shift_L);comma=d.keycode(d.d,ord(','))
                    assert ctrl and comma and d.key(d.d,ctrl,1,0) and d.key(d.d,comma,1,0) and d.key(d.d,comma,0,0) and d.key(d.d,ctrl,0,0)
                    d.sync(d.d,0);key('f')
                    pump(.15);copy('a বাংলা ক্ষি')
                finally:
                    group(0)
                key(Gdk.KEY_End);key('b');copy('a বাংলা ক্ষিb')
                print('PASS actual US/Bangla XKB physical input with GTK-free X11 host',flush=True)
            key('q', ctrl=True)
            out,err = proc.communicate(timeout=5)
            assert proc.returncode == 0 and not out and not err, (proc.returncode, out, err)
            desktop.wait(lambda: not desktop.window_id(d))
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)

    try:
        launch(1, 'Project Zero', 'বাংলা')
        launch(2, 'English', 'সকাল')
    finally:
        d.close(d.d)
    print('PASS two isolated Xlib Compose tables and GTK peer clipboard')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    desktop.exercise = exercise
    desktop.main(parser.parse_args().executable)
