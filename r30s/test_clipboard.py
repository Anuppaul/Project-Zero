"""External interop through the real Xorg clipboard, the editor, and both static apps."""
from pathlib import Path
import ctypes as C,subprocess as sp,sys,time
from test_text import Mixed,oracle,PREVIEW,pixels,records,pinned,CAT
import test_desktop as desktop
from test_desktop import Display,wait,window_id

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
            return received[0].encode()

        def paste(text):
            put(text)
            shortcut('v')
            # Serve selection requests while the native client imports UTF-8.
            pump(.14)
        samples=[PREVIEW,'কিংবা অ্যাপ হ্যাঁ','Bengali বাড়ি দৌড়','কর্ম সূর্য স্বাস্থ্য','র‍্য সফটওয়্যার','Café Café অ্যাপ্লিকেশন','কুঁ কিঁ কো কো']
        o=Mixed()
        mask=records(pinned(exe.parents[1]/'catalogs/expanded.pzc',CAT))[291][2]
        for sample in samples:
            shortcut('a')
            paste(sample)
            raw=copy(sample,all_text=True)
            ref=oracle(o,sample)
            run=sp.check_output([exe.parent/'text-shape'],input=raw,timeout=5)
            assert run==ref
            bmp=sp.check_output([exe.parent/'text-ink'],input=raw,timeout=5)
            assert bmp[54:]==pixels(mask,ref,960,96,32,60,0x1d3b42,256,0xfbf6ed)[0]
        o.close()
        ok('seven XTEST paste/copy exchanges through GTK editor, exact native glyphs and BMP bytes from clipboard data')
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

if __name__=='__main__':
    desktop.exercise=exercise
    desktop.main(Path(sys.argv[1])/'ime-window')
