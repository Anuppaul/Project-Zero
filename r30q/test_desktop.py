"""External desktop integration on a disposable authenticated Xorg.

Run with /usr/bin/python3 -B r30q/test_desktop.py IME_WINDOW [CAPTURE.png].
The native process receives XTEST key events and interoperates with a
separate GTK client via CLIPBOARD. No owner desktop or keyboard is used.
"""
import ctypes as C
import os
from pathlib import Path
import socket
import subprocess as sp
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'r26e'))
from gui_test import Display, auth_record, wait

TITLE = b'Project Zero Input'


def window_id(d):
    root, parent, n = C.c_ulong(), C.c_ulong(), C.c_uint()
    children = C.POINTER(C.c_ulong)()
    assert d.tree(d.d, d.root, C.byref(root), C.byref(parent), C.byref(children), C.byref(n))
    found = []
    try:
        for i in range(n.value):
            name = C.c_char_p()
            if d.fetch(d.d, children[i], C.byref(name)) and name:
                try:
                    if name.value == TITLE:
                        found.append(children[i])
                finally:
                    d.free(C.cast(name, C.c_void_p))
    finally:
        if children:
            d.free(children)
    assert len(found) <= 1, 'Ambiguous target window'
    return found[0] if found else None


def exercise(exe, screenshot):
    import gi
    gi.require_version('Gtk', '3.0')
    gi.require_version('Gdk', '3.0')
    gi.require_version('GdkX11', '3.0')
    from gi.repository import Gtk, Gdk, GdkX11, GLib

    d = Display()
    x = d.x
    x.XMoveWindow.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_int]
    x.XSetInputFocus.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_ulong]
    x.XGetInputFocus.argtypes = [C.c_void_p, C.POINTER(C.c_ulong), C.POINTER(C.c_int)]
    x.XInternAtom.argtypes = [C.c_void_p, C.c_char_p, C.c_int]
    x.XInternAtom.restype = C.c_ulong
    x.XGetSelectionOwner.argtypes = [C.c_void_p, C.c_ulong]
    x.XGetSelectionOwner.restype = C.c_ulong
    atom = x.XInternAtom(d.d, b'CLIPBOARD', 0)
    clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    display = Gdk.Display.get_default()
    context = GLib.MainContext.default()
    results = []
    process = sp.Popen([exe], stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.PIPE)

    def alive():
        if process.poll() is not None:
            raise AssertionError(('Unexpected exit', process.returncode, process.communicate()))
        return True

    def pump(seconds=.06):
        until = time.monotonic() + seconds
        while True:
            alive()
            while context.pending():
                context.iteration(False)
            if time.monotonic() >= until:
                return
            time.sleep(.002)

    def ok(label):
        results.append(label)
        print('PASS', label, flush=True)

    try:
        w = wait(lambda: alive() and window_id(d))
        pump(.09)
        target = GdkX11.X11Window.foreign_new_for_display(display, w)
        assert target
        wait(lambda: alive() and target.is_viewable())
        x.XSetInputFocus(d.d, w, 1, 0)
        d.sync(d.d, 0)
        pump(.12)

        def focused():
            actual, revert = C.c_ulong(), C.c_int()
            x.XGetInputFocus(d.d, C.byref(actual), C.byref(revert))
            assert actual.value == w, ('Lost test focus', actual.value, w)
            alive()

        def send(sym, pressed):
            code = d.keycode(d.d, sym)
            assert code and d.key(d.d, code, int(pressed), 0), ('Missing key', sym)

        def key(sym, ctrl=False, shift=False):
            focused()
            if ctrl:
                send(Gdk.KEY_Control_L, True)
            if shift:
                send(Gdk.KEY_Shift_L, True)
            val = ord(sym) if isinstance(sym, str) else sym
            send(val, True)
            send(val, False)
            if shift:
                send(Gdk.KEY_Shift_L, False)
            if ctrl:
                send(Gdk.KEY_Control_L, False)
            d.sync(d.d, 0)

        def shortcut(letter):
            key(letter, ctrl=True)

        def capture():
            # A foreign GDK window may cache stale dimensions after the label
            # wraps. Read the actual mapped rectangle from the private root.
            assert x.XMoveWindow(d.d, w, 0, 0)
            d.sync(d.d, 0)
            pump(.06)
            x0, y0, width, height = d.geom(w)
            _, _, sw, sh = d.geom(d.root)
            assert (x0, y0) == (0, 0) and 0 < width <= sw and 0 < height <= sh
            image = Gdk.pixbuf_get_from_window(Gdk.get_default_root_window(), x0, y0, width, height)
            assert image and image.get_width() == width and image.get_height() == height
            return image

        def preedit(hex_digits, finish=True):
            focused()
            send(Gdk.KEY_Control_L, True)
            send(Gdk.KEY_Shift_L, True)
            for ch in 'u' + hex_digits:
                send(ord(ch), True)
                send(ord(ch), False)
            d.sync(d.d, 0)
            try:
                if not finish:
                    time.sleep(.075)
                    preedit_frame = capture().get_pixels()
                end = Gdk.KEY_Return if finish else Gdk.KEY_Escape
                send(end, True)
                send(end, False)
            finally:
                send(Gdk.KEY_Shift_L, False)
                send(Gdk.KEY_Control_L, False)
                d.sync(d.d, 0)
            pump()
            if not finish:
                return preedit_frame

        def put(text):
            clipboard.set_text(text, -1)
            display.sync()
            owner = x.XGetSelectionOwner(d.d, atom)
            assert owner
            return owner

        def copy(expected, *, all_text=False, cut=False):
            if all_text:
                shortcut('a')
            owner = put('before-copy')
            shortcut('x' if cut else 'c')
            wait(lambda: alive() and x.XGetSelectionOwner(d.d, atom) not in (0, owner))
            received = []
            clipboard.request_text(lambda cb, text, data: received.append(text), None)
            deadline = time.monotonic() + 4
            while not received and time.monotonic() < deadline:
                pump(.01)
            assert received == [expected], ('CLIPBOARD mismatch', received, expected)
            pump(.02)

        def paste(text):
            put(text)
            shortcut('v')
            # Serve selection requests while the native client imports UTF-8.
            pump(.14)

        focused()
        ok('private Xorg window mapped and focused')
        key('a')
        pump()
        before = capture().get_pixels()
        pending = preedit('995', finish=False)
        assert pending != before, 'No visible preedit'
        assert capture().get_pixels() == before, 'Escape failed to restore original pixels'
        copy('a', all_text=True)
        ok('visible hexadecimal preedit and Escape preserve committed text')

        key(Gdk.KEY_End)
        for unit in ('995', '9cd', '9b7', '9bf'):
            preedit(unit)
        key('b')
        copy('aক্ষিb', all_text=True)
        ok('real XTEST English and Bengali commits via GTK simple context')

        key(Gdk.KEY_End)
        key(Gdk.KEY_Left)
        key(Gdk.KEY_Left, shift=True)
        copy('ক্ষি')
        key(Gdk.KEY_Home)
        key(Gdk.KEY_Right)
        key(Gdk.KEY_Right, shift=True)
        copy('ক্ষি', cut=True)
        copy('ab', all_text=True)
        ok('forward and reverse selection of a whole Bengali cluster, copy and cut')

        paste('aকিb')
        copy('aকিb', all_text=True)
        key(Gdk.KEY_End)
        key(Gdk.KEY_Left)
        key(Gdk.KEY_BackSpace)
        copy('ab', all_text=True)
        paste('aক্ষিb')
        key(Gdk.KEY_Home)
        key(Gdk.KEY_Right)
        key(Gdk.KEY_Delete)
        copy('ab', all_text=True)
        ok('cross-client paste and whole-cluster Backspace and Delete')

        paste('aকিbcক্ষিd')
        key(Gdk.KEY_Home)
        key(Gdk.KEY_Right)
        for _ in range(4):
            key(Gdk.KEY_Right, shift=True)
        copy('কিbcক্ষি')
        key(Gdk.KEY_End)
        key(Gdk.KEY_Left)
        for _ in range(4):
            key(Gdk.KEY_Left, shift=True)
        copy('কিbcক্ষি')
        key('z')
        copy('azd', all_text=True)
        ok('forward and reverse mixed-script selection and replacement')

        paste('ক' * 342)
        copy('azd', all_text=True)
        ok('1,026-byte paste refused, previous committed content preserved')

        literal = '<b>বাংলা</b> & "text"'
        paste(literal)
        copy(literal, all_text=True)
        ok('markup characters preserved as clipboard text')

        # Withhold peer dispatch until the caret has moved after Ctrl+V.
        # An obsolete asynchronous request must never replace the selection.
        put('stale')
        shortcut('v')
        key(Gdk.KEY_Home)
        time.sleep(.08)
        pump(.16)
        copy(literal, all_text=True)
        ok('obsolete clipboard response discarded after caret movement')

        phrase = 'Project Zero   •   বাংলা লেখা'
        paste(phrase)
        copy(phrase, all_text=True)
        key(Gdk.KEY_End)
        pump(.10)
        if screenshot:
            capture().savev(str(screenshot), 'png', [], [])
        ok('mixed English and Bengali round-trip')
        shortcut('a')
        paste('Ae\u0301B')
        key(Gdk.KEY_Home)
        key(Gdk.KEY_Right)
        key(Gdk.KEY_Right, shift=True)
        copy('e\u0301')
        key('z')
        copy('AzB', all_text=True)
        ok('English combining cluster selection and replacement')

        full = 'ক' * 341 + 'a'
        assert len(full.encode()) == 1024
        paste(full)
        copy(full, all_text=True)
        _, _, ww, wh = d.geom(w)
        assert ww <= 800 and wh <= 600, ('window larger than screen', ww, wh)
        key(Gdk.KEY_Home)
        pump(.15)
        first = capture()
        key(Gdk.KEY_End)
        pump(.15)
        last = capture()
        assert first.get_pixels() != last.get_pixels()
        ok('full-capacity viewport remains on screen and responds to Home and End')
        shortcut('a')
        paste(full + 'b')
        copy(full, all_text=True)
        ok('1,024-byte text accepted and 1,025-byte replacement refused')
        # Switch the private server between US English and Bangla (India).
        sp.run(['setxkbmap','-layout','us,in','-variant',',ben'],check=True,timeout=5)
        x.XkbLockGroup.argtypes=[C.c_void_p,C.c_uint,C.c_uint]
        x.XkbLockGroup.restype=C.c_int
        def group(number):
            assert x.XkbLockGroup(d.d,0x100,number)
            d.sync(d.d,0)
            pump(.12)
        group(0)
        shortcut('a')
        key('a')
        key(' ')
        group(1)
        try:
            for ch in 'bexne kd':
                key(ch)
            key(',',shift=True)
            key('f')
            pump(.15)
            copy('a বাংলা ক্ষি', all_text=True)
            paste('সকাল')
            copy('সকাল', all_text=True)
        finally:
            group(0)
        key(Gdk.KEY_End)
        key('b')
        copy('সকালb',all_text=True)
        ok('US and India Bangla XKB groups, native Bengali typing and clipboard shortcuts')
        shortcut('q')
        stdout, stderr = process.communicate(timeout=5)
        assert process.returncode == 0 and not stdout and not stderr, (
            process.returncode, stdout, stderr)
        wait(lambda: not window_id(d))
        ok('Ctrl+Q closed cleanly')
        print('Desktop integration passed', len(results), 'groups')
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        d.close(d.d)


def main(exe, screenshot=None):
    if not __debug__:
        raise SystemExit('Assertions required')
    exe = Path(exe).resolve(strict=True)
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        number = next(n for n in range(300, 360) if not Path(f'/tmp/.X{n}-lock').exists())
        auth = tmp / 'auth'
        auth.write_bytes(auth_record(os.urandom(16), number))
        auth.chmod(0o600)
        os.environ.update(DISPLAY=f'127.0.0.1:{number}', XAUTHORITY=str(auth),
                          HOME=folder, XDG_RUNTIME_DIR=folder, GDK_BACKEND='x11',
                          NO_AT_BRIDGE='1', GTK_IM_MODULE='gtk-im-context-simple',
                          LC_ALL='C.UTF-8', GSETTINGS_BACKEND='memory')
        for name in ('WAYLAND_DISPLAY', 'DBUS_SESSION_BUS_ADDRESS', 'GTK_MODULES'):
            os.environ.pop(name, None)
        server = sp.Popen(['Xorg', f':{number}', '-config', str(ROOT/'r26e/xorg.conf'),
                           '-noreset', '-nolisten', 'unix', '-nolisten', 'local',
                           '-listen', 'tcp', '-auth', str(auth), '-logfile', str(tmp/'xorg.log'),
                           '-novtswitch', '-sharevts'], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        try:
            def ready():
                assert server.poll() is None, 'private Xorg failed to start'
                try:
                    with socket.create_connection(('127.0.0.1', 6000+number), timeout=.2):
                        return True
                except OSError:
                    return False
            wait(ready)
            exercise(exe, screenshot)
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except sp.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)


if __name__ == '__main__':
    main(*sys.argv[1:])
