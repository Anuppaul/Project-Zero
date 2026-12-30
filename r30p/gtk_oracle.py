"""External oracle: synchronous GTK 3 signal -> pinned native composition state.

Run on Linux x86-64 (GTK 3, ICU, Xorg dummy driver), with:
  /usr/bin/python3 -B r30p/gtk_oracle.py r30next/fixtures

This is verification tooling, not a delivered desktop input-method frontend.
Gdk key events are synthetic, filtered by a real Gtk.IMContextSimple attached
to an actual Xorg window. Native machine code executes inside callbacks.
"""
import ctypes as C
import ctypes.util
import hashlib
import mmap
import os
from pathlib import Path
import socket
import statistics
import struct
import subprocess as sp
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "r26e"))
from gui_test import wait, auth_record

PIN = "6a8804aa8e226b2f20caf24a8d0d00e7a80ad40498604564e5188938a37068f0"
CLI_PIN = "26ec0c40c4501110441c011b853db90ae353a5ea30004df1a79a733cf4d8ed5b"
STATE_SIZE = 2068
U, Q, P, I = C.c_uint32, C.c_uint64, C.c_void_p, C.c_int32
HEADER = struct.Struct("<5I")
WIRE = struct.Struct("<4I")


def native_ime(folder):
    raw = (folder / "287.bin").read_bytes()
    assert hashlib.sha256((folder / "ime-edit").read_bytes()).hexdigest() == CLI_PIN, "native consumer pin mismatch"
    assert hashlib.sha256(raw).hexdigest() == PIN, "native composition pin mismatch"
    buf = mmap.mmap(-1, len(raw), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    buf.write(raw)
    addr = C.addressof(C.c_char.from_buffer(buf))
    libc = C.CDLL(None)
    libc.mprotect.argtypes = [P, C.c_size_t, I]
    libc.mprotect.restype = I
    assert libc.mprotect(P(addr), len(raw), mmap.PROT_READ | mmap.PROT_EXEC) == 0
    return buf, C.CFUNCTYPE(C.c_int64, P, U, P, Q, U, U)(addr)


class Graphemes:
    """ICU UText independently supplies UTF-8 byte boundaries."""

    def __init__(self):
        soname = ctypes.util.find_library("icuuc")
        assert soname, "ICU shared library unavailable"
        self.version = soname.split(".")[-1]
        self.icu = C.CDLL(soname)

        def api(name, restype, *args):
            f = getattr(self.icu, name + "_" + self.version)
            f.argtypes, f.restype = args, restype
            return f

        self.open_text = api("utext_openUTF8", P, P, P, C.c_int64, P)
        self.close_text = api("utext_close", P, P)
        self.open_iter = api("ubrk_open", P, I, C.c_char_p, P, I, P)
        self.close_iter = api("ubrk_close", None, P)
        self.assign = api("ubrk_setUText", None, P, P, P)
        self.first = api("ubrk_first", I, P)
        self.advance = api("ubrk_next", I, P)
        status = I()
        self.iterator = self.open_iter(0, b"root", None, 0, C.byref(status))
        assert self.iterator and status.value <= 0

    def close(self):
        self.close_iter(self.iterator)

    def stops(self, data):
        status = I()
        text = self.open_text(None, data, len(data), C.byref(status))
        assert text and status.value <= 0
        try:
            self.assign(self.iterator, text, C.byref(status))
            assert status.value <= 0
            result, pos = [], self.first(self.iterator)
            while pos != -1:
                result.append(pos)
                pos = self.advance(self.iterator)
            assert result[0] == 0 and result[-1] == len(data)
            return result
        finally:
            self.close_text(text)


class LiveState:
    """Tests the native callable synchronously, using an independent oracle."""

    def __init__(self, ime, boundaries, folder):
        self.ime, self.boundaries, self.folder = ime, boundaries, folder
        self.state = C.create_string_buffer(STATE_SIZE)
        self.model = b"", 0, 0, b"", 0
        self.events, self.packets, self.timings = [], [], []
        self.signals = {"commit": 0, "preedit-changed": 0}

    def transition(self, op, text="", a=0, b=0):
        data = text.encode("utf-8")
        s, c, k, pre, pc = self.model
        if op == 0:
            assert a in self.boundaries.stops(data)
            expected = (s, c, k, data, a)
        elif op == 2:
            expected = (s, c, k, b"", 0)
        elif op == 3:
            assert a in self.boundaries.stops(s) and b in self.boundaries.stops(s)
            expected = (s, a, b, b"", 0)
        else:
            l, r = sorted((c, k))
            if op in (4, 5) and l == r:
                offsets = self.boundaries.stops(s)
                i = offsets.index(l)
                if op == 4 and i:
                    l = offsets[i - 1]
                elif op == 5 and i + 1 < len(offsets):
                    r = offsets[i + 1]
            if op == 6:
                assert pre
                data = pre
            new = s[:l] + data + s[r:]
            pos = next(i for i in self.boundaries.stops(new) if i >= l + len(data))
            expected = (new, pos, pos, b"", 0)
        wire_data = text.encode("utf-8")
        start = time.perf_counter_ns()
        result = self.ime(self.state, op, wire_data or None, len(wire_data), a, b)
        self.timings.append(time.perf_counter_ns() - start)
        self.model = expected
        s, c, k, pre, pc = expected
        assert result == len(s), (op, text, a, b, result)
        packed = HEADER.pack(len(s), c, k, len(pre), pc) + s.ljust(1024, b"\0") + pre.ljust(1024, b"\0")
        assert self.state.raw == packed, (op, text, a, b)
        self.events.append((op, text, a, b))
        self.packets.append(WIRE.pack(op, len(wire_data), a, b) + wire_data)

    def preedit(self, text, pos):
        self.transition(0, text, len(text[:pos].encode("utf-8")))

    def text(self):
        return self.model[0].decode("utf-8")

    def pending(self):
        return self.model[3].decode("utf-8")

    def replay(self):
        wire = b"".join(self.packets)
        got = sp.run([self.folder / "ime-edit"], input=wire, capture_output=True, timeout=5)
        assert got.returncode == 0 and got.stdout == self.state.raw and not got.stderr


class WindowInput:
    def __init__(self, Gtk, Gdk, state):
        self.Gtk, self.Gdk, self.state = Gtk, Gdk, state
        self.window = Gtk.Window()
        self.window.show_all()
        self.context = Gtk.IMContextSimple.new()
        self.context.set_client_window(self.window.get_window())
        self.errors = []

        # PyGObject reports callback exceptions rather than propagating them
        # into filter_keypress(), so record and rethrow explicitly.
        def guarded(signal, fn):
            def handle(*args):
                try:
                    state.signals[signal] += 1
                    fn(*args)
                except Exception as error:
                    self.errors.append(error)
            return handle

        def changed(ctx):
            text, attrs, pos = ctx.get_preedit_string()
            assert 0 <= pos <= len(text)
            state.preedit(text, pos)

        self.context.connect("preedit-changed", guarded("preedit-changed", changed))
        self.context.connect("commit", guarded("commit", lambda ctx, text: state.transition(1, text)))
        self.context.focus_in()

    def check(self):
        if self.errors:
            raise self.errors[0]

    def key(self, key, ctrl=False):
        Gdk = self.Gdk
        event = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        event.window = self.window.get_window()
        event.keyval = key
        event.state = Gdk.ModifierType(5 if ctrl else 0)
        ok, entries = Gdk.Keymap.get_for_display(self.window.get_display()).get_entries_for_keyval(key)
        assert ok and entries, (key, "unmapped synthetic test key")
        event.hardware_keycode = entries[0].keycode
        event.set_device(self.window.get_display().get_default_seat().get_keyboard())
        handled = self.context.filter_keypress(event.key)
        self.check()
        assert handled, (key, ctrl, "unhandled GTK key")

    def hex_start(self, token):
        self.key(self.Gdk.KEY_U, True)
        for char in token:
            self.key(ord(char), True)

    def hex(self, token, end=None):
        self.hex_start(token)
        self.key(self.Gdk.KEY_Return if end is None else end, True)

    def reset(self):
        self.context.reset()
        self.check()

    def close(self):
        self.context.focus_out()
        self.check()
        self.window.destroy()


def session(folder):
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk
    mapping, ime = native_ime(folder)
    oracle = Graphemes()
    one = LiveState(ime, oracle, folder)
    two = LiveState(ime, oracle, folder)
    a = WindowInput(Gtk, Gdk, one)
    b = WindowInput(Gtk, Gdk, two)
    scenarios = 0
    try:
        # English, accents, Bengali consonant, virama, conjunct, vowel sign.
        a.key(ord("A"))
        a.hex("65")
        a.hex("301")
        assert one.text() == "Ae\u0301"
        a.hex("995")
        a.hex("9cd")
        a.hex("9b7")
        a.hex("9bf")
        assert one.text() == "Ae\u0301ক্ষি"
        assert len(one.boundaries.stops(one.model[0])) == 4
        scenarios += 1

        # Cancel pending hexadecimal input via a genuine GTK signal.
        old = one.state.raw
        a.hex_start("62")
        assert one.pending() and one.text() == "Ae\u0301ক্ষি"
        a.key(Gdk.KEY_Escape, True)
        assert one.state.raw == old
        scenarios += 1

        # Both orientations of selection, replacement via GTK commit.
        a_offset = len("A".encode())
        end = len(one.model[0])
        one.transition(3, a=end, b=a_offset)
        a.hex("985")
        assert one.text() == "Aঅ"
        one.transition(3, a=0, b=len(one.model[0]))
        a.hex("995")
        a.hex("9bf")
        assert one.text() == "কি"
        scenarios += 1

        # Whole grapheme deletion from each side of a Bengali cluster.
        one.transition(4)
        assert one.text() == ""
        a.key(ord("X"))
        a.hex("995"); a.hex("9bf"); a.key(ord("Y"))
        assert one.text() == "XকিY"
        one.transition(3, a=1,b=1)
        one.transition(5)
        assert one.text() == "XY"
        scenarios += 1

        # GTK reset abandons preedit and preserves selection/committed bytes.
        one.transition(3, a=0,b=2)
        a.hex_start("9")
        assert one.pending()
        a.reset()
        assert one.text() == "XY" and not one.pending() and one.model[1:3] == (0, 2)
        scenarios += 1

        # Independent input windows and states cannot contaminate one another.
        one_before = one.state.raw
        b.key(ord("B")); b.hex("995"); b.hex("9bf")
        assert two.text() == "Bকি" and one.state.raw == one_before
        two_before = two.state.raw
        a.key(ord("Z"))
        assert one.text() == "Z" and two.state.raw == two_before
        scenarios += 1

        # Commit into a selection while GTK emits an intermediate preedit.
        two.transition(3,a=0,b=1)
        a_before = one.state.raw
        b.hex_start("43")
        assert two.pending() and two.model[:3] == ("Bকি".encode(),0,1)
        b.key(Gdk.KEY_Return,True)
        assert two.text() == "Cকি" and not two.pending() and one.state.raw == a_before
        scenarios += 1

        # Full state from the callable must match the actual pinned CLI.
        one.replay(); two.replay()
        scenarios += 1
    finally:
        a.close(); b.close()
        oracle.close()
        mapping.close()
    times = sorted(one.timings + two.timings)
    signal_counts = {k: one.signals[k] + two.signals[k] for k in one.signals}
    print(f"C-live: {scenarios} real GTK IMContextSimple scenario groups; {sum(signal_counts.values())} signals {signal_counts}; "
          f"{len(times)} synchronous native transitions; 2 byte-exact CLI replays; ICU {oracle.version}.")
    print(f"Native callable invocation elapsed ns, including Python ctypes/timer overhead: "
          f"median={statistics.median(times):.0f}, p95={times[(len(times)*95+99)//100-1]}, max={max(times)}; noncomparative sample.")


def main():
    folder = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        auth = t / "auth"
        cookie = os.urandom(16)
        display = next(i for i in range(240, 290) if not Path(f"/tmp/.X{i}-lock").exists())
        auth.write_bytes(auth_record(cookie, display))
        auth.chmod(0o600)
        os.environ.update(DISPLAY=f"127.0.0.1:{display}", XAUTHORITY=str(auth),
                          GDK_BACKEND="x11", NO_AT_BRIDGE="1", LC_ALL="C.UTF-8")
        log = t / "xorg.log"
        server = sp.Popen(["Xorg", f":{display}", "-config", str(ROOT / "r26e/xorg.conf"),
                           "-noreset", "-nolisten", "unix", "-nolisten", "local",
                           "-listen", "tcp", "-auth", str(auth), "-logfile", str(log),
                           "-novtswitch", "-sharevts"], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        try:
            def ready():
                assert server.poll() is None, "private Xorg failed to start"
                try:
                    with socket.create_connection(("127.0.0.1", 6000 + display), timeout=.2):
                        return True
                except OSError:
                    return False
            wait(ready)
            session(folder)
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except sp.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)


if __name__ == "__main__":
    main()
