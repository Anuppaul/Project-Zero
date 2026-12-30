"""Paired authenticated Xorg selection and clipboard timings.

Use /usr/bin/python3 -B r30r/benchmark.py r30q/ime-window r30r/ime-visual timings.json
Both processes stay alive. Wall time begins before XTEST injection and
ends on text receipt in a second GTK client. Includes IPC and harness work.
Startup, paste, focus, sentinel takeover, settling and checks are outside
the measured interval. No rendering or frame-completion claim.
"""
import ctypes as C
import hashlib
import json
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'r30q'))
import test_desktop as desktop

SAMPLES, WARM, STEPS, SEED = 30, 5, 16, 30312
CASES = {
    'english': list('Project Zero: Review'),
    'mixed': ['P', 'Z', ' ', 'বাং', 'লা', ' ', 'লে', 'খা', ':', ' ', 'কি', ' ',
              'ক্ষি', ' ', 'এ', 'বং', ' ', 'a', 'b', 'c'],
}


def exercise(old, args):
    import gi
    gi.require_version('Gtk', '3.0')
    gi.require_version('Gdk', '3.0')
    gi.require_version('GdkX11', '3.0')
    gi.require_version('Pango', '1.0')
    from gi.repository import Gtk, Gdk, GdkX11, GLib, Pango
    new, output = args
    paths = {'baseline': old, 'candidate': new}
    hashes = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()}
    assert hashes['baseline'] == 'ffe9db1378a8e58b580bb737460b356c615f95ef50e7017cd36d54d71d28dfb9'
    d = desktop.Display()
    x = d.x
    x.XRaiseWindow.argtypes = [C.c_void_p, C.c_ulong]
    x.XSetInputFocus.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_ulong]
    x.XGetInputFocus.argtypes = [C.c_void_p, C.POINTER(C.c_ulong), C.POINTER(C.c_int)]
    x.XInternAtom.argtypes = [C.c_void_p, C.c_char_p, C.c_int]
    x.XInternAtom.restype = C.c_ulong
    x.XGetSelectionOwner.argtypes = [C.c_void_p, C.c_ulong]
    x.XGetSelectionOwner.restype = C.c_ulong
    atom = x.XInternAtom(d.d, b'CLIPBOARD', 0)
    display = Gdk.Display.get_default()
    clip = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    ctx = GLib.MainContext.default()
    events = []
    clip.connect('owner-change', lambda *_: events.append(True))
    wins, procs, owners = {}, {}, {}
    rng = random.Random(SEED)
    rows = []

    def windows():
        root, parent, count = C.c_ulong(), C.c_ulong(), C.c_uint()
        children = C.POINTER(C.c_ulong)()
        assert d.tree(d.d, d.root, C.byref(root), C.byref(parent),
                      C.byref(children), C.byref(count))
        found = set()
        try:
            for w in children[:count.value]:
                name = C.c_char_p()
                if d.fetch(d.d, w, C.byref(name)) and name:
                    try:
                        if name.value == desktop.TITLE:
                            found.add(w)
                    finally:
                        d.free(C.cast(name, C.c_void_p))
        finally:
            if children:
                d.free(children)
        return found

    def settle(seconds):
        until = time.monotonic() + seconds
        while True:
            while ctx.pending():
                ctx.iteration(False)
            if time.monotonic() >= until:
                return
            time.sleep(.001)

    def focus(mode):
        w = wins[mode]
        assert procs[mode].poll() is None
        x.XRaiseWindow(d.d, w)
        x.XSetInputFocus(d.d, w, 1, 0)
        d.sync(d.d, 0)
        settle(.04)
        actual, revert = C.c_ulong(), C.c_int()
        x.XGetInputFocus(d.d, C.byref(actual), C.byref(revert))
        assert actual.value == w

    def put(text):
        clip.set_text(text, -1)
        display.sync()
        settle(.008)
        owner = x.XGetSelectionOwner(d.d, atom)
        assert owner
        return owner

    def chord(*keys):
        codes = [d.keycode(d.d, sym) for sym in keys]
        assert all(codes)
        return [(c, 1) for c in codes] + [(c, 0) for c in reversed(codes)]

    def ctrl(key):
        return chord(Gdk.KEY_Control_L, ord(key))

    def send(sequence):
        for code, pressed in sequence:
            assert d.key(d.d, code, pressed, 0)
        d.sync(d.d, 0)

    def measure(mode, sequence, expected):
        focus(mode)
        sentinel = put('owned by the measuring client')
        events.clear()
        answer = []
        def receive(_, text, data):
            answer.append((time.perf_counter_ns(), text))
        # Block on GDK events without spinning or adding a sleep to the clock.
        timer = GLib.timeout_add(3000, lambda: False)
        start = time.perf_counter_ns()
        send(sequence)
        deadline = start + 3_000_000_000
        while True:
            assert time.perf_counter_ns() < deadline, 'No CLIPBOARD ownership change'
            ctx.iteration(True)
            if events:
                events.clear()
                owner = x.XGetSelectionOwner(d.d, atom)
                if owner and owner != sentinel:
                    break
        clip.request_text(receive, None)
        while not answer:
            assert time.perf_counter_ns() < deadline, 'CLIPBOARD read timed out'
            ctx.iteration(True)
        (end, result), = answer
        assert end < deadline and GLib.source_remove(timer)
        assert result == expected, (mode, result, expected)
        assert owner == owners.setdefault(mode, owner)
        return end - start

    try:
        for mode, path in paths.items():
            procs[mode] = subprocess.Popen([path], stdin=subprocess.DEVNULL,
                                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            w, = desktop.wait(lambda: windows() - set(wins.values()))
            target = GdkX11.X11Window.foreign_new_for_display(display, w)
            assert target
            desktop.wait(target.is_viewable)
            wins[mode] = w
        assert windows() == set(wins.values())
        shift = d.keycode(d.d, Gdk.KEY_Shift_L)
        assert shift
        for case, clusters in CASES.items():
            text = ''.join(clusters)
            assert len(clusters) > STEPS
            for mode in paths:
                focus(mode)
                put(text)
                send(ctrl('a') + ctrl('v'))
                settle(.15)
                measure(mode, ctrl('a') + ctrl('c'), text)
            assert len(set(owners.values())) == len(paths)
            for direction, start, arrow, expected in [
                ('right', Gdk.KEY_Home, Gdk.KEY_Right, ''.join(clusters[:STEPS])),
                ('left', Gdk.KEY_End, Gdk.KEY_Left, ''.join(clusters[-STEPS:])),
            ]:
                sequence = (chord(start) + [(shift, 1)] + chord(arrow)*STEPS
                            + [(shift, 0)] + ctrl('c'))
                reverse = [False, True] * (SAMPLES//2)
                rng.shuffle(reverse)
                for pair in range(1-WARM, SAMPLES+1):
                    order = list(paths)
                    if pair < 1:
                        rng.shuffle(order)
                    elif reverse[pair-1]:
                        order.reverse()
                    for position, mode in enumerate(order):
                        ns = measure(mode, sequence, expected)
                        if pair > 0:
                            rows.append(dict(case=case, direction=direction, pair=pair,
                                             position=position, mode=mode, wall_ns=ns))
                for mode in paths:
                    t = sorted(r['wall_ns']/1e6 for r in rows if r['case'] == case
                               and r['direction'] == direction and r['mode'] == mode)
                    assert len(t) == SAMPLES
                    p95 = t[(95*len(t)+99)//100 - 1]
                    print(f'{case}/{direction}/{mode}: median={statistics.median(t):.3f}ms '
                          f'p95={p95:.3f}ms n={len(t)}', flush=True)
        for mode, p in procs.items():
            focus(mode)
            send(ctrl('q'))
            out, err = p.communicate(timeout=5)
            assert p.returncode == 0 and not out and not err, (p.returncode, out, err)
        assert not windows()
    finally:
        for p in procs.values():
            if p.poll() is None:
                p.kill()
                p.wait(timeout=5)
        d.close(d.d)
    assert len(rows) == 2*len(paths)*len(CASES)*SAMPLES
    report = dict(sha256=hashes, pango=Pango.version_string(), clusters=CASES,
                  seed=SEED, steps=STEPS, samples=SAMPLES, warmups=WARM, rows=rows)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print('PASS', len(rows), 'timed XTEST-to-clipboard transactions with exact output')


if __name__ == '__main__':
    old, new, destination = map(Path, sys.argv[1:])
    # Use the unchanged authenticated private Xorg lifecycle and GTK environment.
    desktop.exercise = exercise
    desktop.main(old, (new.resolve(strict=True), destination))
